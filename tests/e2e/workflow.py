"""Exercise the synthetic workspace through the production Compose frontend."""

import json
import os
import re
import socket
import subprocess
from pathlib import Path
from secrets import token_hex, token_urlsafe

import pymupdf
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SCAN = ROOT / "data/synthetic/examples/DOC-P006-E02.pdf"
PROVISION = """
import json
import sys

from sqlalchemy.orm import Session

from app.core.database import database_engine
from app.knowledge.corpus import load_chunks
from app.users import create_user

if not load_chunks():
    raise RuntimeError("The container has no reference corpus")

engine = database_engine()
with Session(engine) as session:
    for role, password in json.load(sys.stdin).items():
        create_user(session, f"e2e-{role}", password, role)
engine.dispose()
"""


def log_in(page, role, password):
    page.get_by_label("Nom d’utilisateur").fill(f"e2e-{role}")
    page.locator("input[name=password]").fill(password)
    with page.expect_response(lambda r: r.url.endswith("/api/v1/auth/login")) as result:
        page.get_by_role("button", name="Se connecter", exact=True).click()
    response = result.value
    assert response.status == 200
    assert response.headers["cache-control"] == "no-store"
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def create_exam(page, code, date, baseline=False):
    page.get_by_role("button", name="Nouvel examen", exact=True).click()
    page.get_by_label("Code examen").fill(code)
    page.get_by_label("Date de l’examen").fill(date)
    page.get_by_label("Modalité").fill("CT")
    page.get_by_label("Épaisseur de coupe (mm, facultatif)").fill("3")
    if baseline:
        page.get_by_label("Examen de référence").check()
    with page.expect_response(
        lambda r: r.url.endswith("/examinations") and r.request.method == "POST"
    ) as result:
        page.get_by_role("button", name="Créer l’examen").click()
    assert result.value.status == 201
    return result.value.json()["id"]


def report_text(day, size, comparison=""):
    return (
        "DOCUMENT FICTIF - DONNÉES SYNTHÉTIQUES\nTDM de surveillance\n"
        f"Patient P001 - examen du {day}\n\n"
        "Résultat : nodule pulmonaire, siège lobe supérieur droit [repère R1].\n"
        f"Actuellement : {size} mm (grand axe){comparison}.\n\n"
        "Aucune nouvelle lésion identifiée.\n"
    )


def as_pdf(text):
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((55, 90), text)
        return pdf.tobytes()


def upload(page, url, name, media_type, content):
    page.goto(url)
    page.locator("#document-file").set_input_files(
        {"name": name, "mimeType": media_type, "buffer": content}
    )
    with page.expect_response(
        lambda r: r.url.endswith("/documents") and r.request.method == "POST",
        timeout=60_000,
    ) as result:
        page.get_by_role("button", name="Importer le document").click()
    assert result.value.status == 201
    expect(page.get_by_role("heading", name="Aperçu du compte rendu")).to_be_visible()
    return result.value.json()["id"]


def review_extraction(page, url, size, try_inconsistent=False):
    page.goto(url)
    page.get_by_role("button", name=re.compile("^Lancer l")).click()
    page.locator(".ai-chips button").filter(has_text="Mesure actuelle").first.click()
    expect(page.locator(".ai-text mark")).to_contain_text(f"{size} mm")
    measure = page.locator("input[type=number]").first
    reason = page.get_by_label(re.compile("^Motif de relecture"))
    save = page.get_by_role("button", name="Enregistrer la relecture")
    if try_inconsistent:
        measure.fill("99")
        reason.fill("Valeur synthétique à corriger")
        with page.expect_response(
            lambda r: r.url.endswith("/reviews") and r.request.method == "POST"
        ) as result:
            save.click()
        assert result.value.status == 201
        expect(page.locator(".ai-validation")).to_contain_text("1 erreur")
        measure.fill(str(size))
    reason.fill("Mesure et source relues.")
    page.locator("select").filter(
        has=page.locator("option[value=validated]")
    ).select_option("validated")
    expect(save).to_be_disabled()
    page.locator(".ai-check input").check()
    with page.expect_response(
        lambda r: r.url.endswith("/reviews") and r.request.method == "POST"
    ) as result:
        save.click()
    assert result.value.status == 201
    expect(page.locator('a[href^="#recist/"]')).to_be_visible()


def save_screenshot(page, name):
    destination = os.getenv("ONCOTRACK_E2E_SCREENSHOTS")
    if destination:
        folder = Path(destination)
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(
            path=folder / f"{name}.png", full_page=True, animations="disabled"
        )


def run_workflow(page, url, passwords):
    api = url + "/api/v1"
    request = page.request
    assert request.get(f"{api}/health/ready").ok
    assert request.get(f"{url}/openapi.json").json()["paths"]["/api/v1/patients"]
    assert request.get(f"{url}/docs").ok
    assert request.get(f"{api}/patients").status == 401
    response = page.goto(url + "/#patients")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    admin = log_in(page, "admin", passwords["admin"])
    page.get_by_role("button", name="Nouveau patient").click()
    page.get_by_label("Code patient").fill("P001")
    with page.expect_response(
        lambda r: r.url.endswith("/patients") and r.request.method == "POST"
    ) as result:
        page.get_by_role("button", name="Créer le patient").click()
    assert result.value.status == 201
    patient = result.value.json()["id"]
    page.goto(url + "/#patients")
    expect(page.get_by_role("link", name="Ouvrir le dossier")).to_be_visible()
    save_screenshot(page, "patients")
    page.goto(f"{url}/#examinations/{patient}")
    first = create_exam(page, "E01", "2024-01-12", baseline=True)
    second = create_exam(page, "E02", "2024-03-12")
    # Keep the OCR fixture off the selected longitudinal history.
    scan_exam = create_exam(page, "E03", "2024-04-12")
    upload_path = f"{api}/examinations/{first}/documents"
    response = request.post(
        upload_path,
        headers={
            **admin,
            "Content-Type": "application/pdf",
            "X-Filename": "invalide.pdf",
        },
        data=b"Un simple fichier texte.",
    )
    assert response.status == 422
    assert request.get(upload_path, headers=admin).json() == []

    prefix = f"{url}/#documents/{patient}"
    original = as_pdf(report_text("12/01/2024", 20))
    baseline = upload(
        page, f"{prefix}/{first}", "reference.pdf", "application/pdf", original
    )
    image = page.get_by_role("img", name="Aperçu du document, page 1")
    expect(image).to_be_visible()
    page.wait_for_function(
        "image => image.complete && image.naturalWidth > 0", arg=image.element_handle()
    )
    save_screenshot(page, "document")
    source = f"{api}/documents/{baseline}/content"
    assert request.get(source).status == 401
    response = request.get(source, headers=admin)
    assert response.headers["cache-control"] == "no-store"
    assert response.body() == original
    followup = upload(
        page,
        f"{prefix}/{second}",
        "suivi.txt",
        "text/plain",
        report_text("12/03/2024", 13, ", contre 20 mm (grand axe)").encode(),
    )
    scanned = upload(
        page, f"{prefix}/{scan_exam}", SCAN.name, "application/pdf", SCAN.read_bytes()
    )
    scan_result = request.get(f"{api}/documents/{scanned}/text", headers=admin)
    assert scan_result.ok
    pages = scan_result.json()["pages"]
    assert any(item["source"] == "ocr" and item["text"].strip() for item in pages)
    print(
        "Patient, examinations, PDF and TXT import, preview and French OCR verified.",
        flush=True,
    )

    with page.expect_response(
        lambda r: r.url.endswith("/api/v1/auth/logout")
    ) as result:
        page.get_by_role("button", name="Se déconnecter").click()
    assert result.value.status == 204
    assert request.get(f"{api}/patients", headers=admin).status == 401
    page.goto(url + "/#patients")
    reviewer = log_in(page, "reviewer", passwords["reviewer"])
    expect(page.get_by_role("link", name="Ouvrir le dossier")).to_be_visible()
    expect(page.get_by_role("button", name="Nouveau patient")).to_have_count(0)
    assert (
        request.post(f"{api}/patients", headers=reviewer, data={"code": "P002"}).status
        == 403
    )
    review_extraction(page, f"{url}/#analysis/{patient}/{first}/{baseline}", 20, True)
    save_screenshot(page, "analyse")
    review_extraction(page, f"{url}/#analysis/{patient}/{second}/{followup}", 13)

    page.goto(f"{url}/#recist/{patient}")
    page.get_by_label("Version du 2024-01-12").select_option(index=1)
    page.get_by_label("Version du 2024-03-12").select_option(index=1)
    page.get_by_role("button", name="Afficher le suivi").click()
    expect(page.locator(".ai-chart")).to_be_visible()
    page.locator(".ai-target input[type=checkbox]").first.check()
    calculate = page.get_by_role("button", name="Calculer RECIST")
    expect(calculate).to_be_disabled()
    page.locator(".ai-check input").last.check()
    with page.expect_response(lambda r: r.url.endswith("/analysis/recist")) as result:
        calculate.click()
    assert result.value.status == 200 and result.value.json()["category"] == "PR"
    expect(page.locator(".ai-outcome")).to_contain_text("PR")
    save_screenshot(page, "recist")
    print(
        "Evidence correction, human review and RECIST PR (20 to 13 mm) verified.",
        flush=True,
    )

    with page.expect_response(
        lambda r: r.url.endswith("/reports") and r.request.method == "POST"
    ) as result:
        page.get_by_role("button", name=re.compile("^Créer un pré")).click()
    assert result.value.status == 201
    report_id = result.value.json()["id"]
    expect(page.locator(".report-source")).to_have_count(2)
    download = page.get_by_role("button", name="Télécharger le PDF")
    expect(download).to_have_count(0)
    pdf_url = f"{api}/reports/{report_id}/pdf"
    assert request.get(pdf_url, headers=reviewer).status == 409
    page.get_by_label("Motif de la décision").fill("Sources et mesures vérifiées.")
    page.get_by_role("button", name=re.compile("^Approuver la synth")).click()
    expect(page.locator(".report-status")).to_have_text("Approuvée")
    save_screenshot(page, "synthese")
    with page.expect_download() as event:
        download.click()
    with pymupdf.open(event.value.path(), filetype="pdf") as pdf:
        text = " ".join(p.get_text() for p in pdf)
        assert "Réponse partielle des cibles" in text
        assert "[S1.1]" in text and "[S2.1]" in text
        assert "Sources et mesures vérifiées." in text
    page.locator(".report-source").first.get_by_role(
        "link", name="Ouvrir le document"
    ).click()
    expect(page.get_by_role("heading", name="Aperçu du compte rendu")).to_be_visible()
    page.goto(url + "/#benchmark")
    expect(page.get_by_role("heading", name=re.compile("Benchmark"))).to_be_visible()
    page.goto(url + "/#dashboard")
    expect(page.get_by_role("link", name="Services opérationnels")).to_be_visible()
    save_screenshot(page, "dashboard")
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    save_screenshot(page, "dashboard-mobile")
    print(
        "Draft export gate, approval, downloaded PDF and source link verified.",
        flush=True,
    )


def main():
    with socket.socket() as backend, socket.socket() as frontend:
        backend.bind(("127.0.0.1", 0))
        frontend.bind(("127.0.0.1", 0))
        backend_port = backend.getsockname()[1]
        frontend_port = frontend.getsockname()[1]
    project = f"oncotrack-e2e-{token_hex(5)}"
    environment = {
        **os.environ,
        "POSTGRES_DB": "oncotrack_e2e",
        "POSTGRES_USER": "oncotrack_e2e",
        "POSTGRES_PASSWORD": token_urlsafe(24),
        "BACKEND_PORT": str(backend_port),
        "FRONTEND_PORT": str(frontend_port),
    }
    passwords = {role: token_urlsafe(24) for role in ("admin", "reviewer")}

    def compose(*args, **options):
        return subprocess.run(
            ["docker", "compose", "--project-name", project, *args],
            cwd=ROOT,
            env=environment,
            text=True,
            **options,
        )

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.getenv("ONCOTRACK_E2E_BROWSER_EXECUTABLE"),
        )
        try:
            compose("up", "--build", "--wait", "--wait-timeout", "120", check=True)
            compose(
                "exec",
                "-T",
                "backend",
                "python",
                "-c",
                PROVISION,
                input=json.dumps(passwords),
                check=True,
            )
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(15_000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            run_workflow(page, f"http://127.0.0.1:{frontend_port}", passwords)
            assert not errors, errors
        except Exception:
            compose("ps", "--all")
            compose("logs", "--no-color", "--tail", "30")
            raise
        finally:
            browser.close()
            compose("down", "--volumes", check=True)


if __name__ == "__main__":
    main()
