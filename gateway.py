from fastapi import FastAPI

from shared.db import init_db
from udyam_portal.app import app as udyam_app
from jansamarth_portal.app import app as jansamarth_app
from digilocker_portal.app import app as digilocker_app
from gst_portal.app import app as gst_app
from itr_portal.app import app as itr_app
from cibil_portal.app import app as cibil_app
from bank_portal.app import app as bank_app

init_db()
root = FastAPI(title="MSME Mock Portals Gateway (Local Mock)")

root.mount("/udyam", udyam_app)
root.mount("/jansamarth", jansamarth_app)
root.mount("/digilocker", digilocker_app)
root.mount("/gst", gst_app)
root.mount("/itr", itr_app)
root.mount("/cibil", cibil_app)
root.mount("/bank", bank_app)


@root.get("/")
def index():
    return {
        "portals": [
            "/udyam", "/jansamarth", "/digilocker",
            "/gst", "/itr", "/cibil", "/bank",
        ]
    }
