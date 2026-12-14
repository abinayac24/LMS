"""Top-level router for the LMS module."""

from fastapi import APIRouter

from app.modules.lms.assignments import router as assignments_router
from app.modules.library.tenant_router import router as library_router
from app.modules.lms.catalog_api import router as dataset_catalog_router
from app.modules.lms.categories import router as categories_router
from app.modules.lms.courses import router as courses_router
from app.modules.lms.coursework import router as coursework_router
from app.modules.lms.coursework_ops import router as coursework_ops_router
from app.modules.lms.dashboard import router as dashboard_router
from app.modules.lms.dataset_setup import router as dataset_setup_router
from app.modules.lms.file_access import router as file_access_router
from app.modules.lms.files import router as files_router
from app.modules.lms.import_packages import router as import_packages_router
from app.modules.lms.moodle_submissions import router as moodle_submissions_router
from app.modules.lms.instructors import router as instructors_router
from app.modules.lms.learning import router as learning_router
from app.modules.lms.lessons import router as lessons_router
from app.modules.lms.progress import router as progress_router
from app.modules.lms.revisions import router as revisions_router
from app.modules.lms.scoping import register_lms_authz
from app.modules.lms.structure import router as structure_router

# ABAC: register course scope resolver once per process
register_lms_authz()

router = APIRouter()
router.include_router(categories_router)
router.include_router(courses_router)
router.include_router(instructors_router)
router.include_router(structure_router)
router.include_router(lessons_router)
router.include_router(revisions_router)
router.include_router(files_router)
router.include_router(file_access_router)
router.include_router(moodle_submissions_router)
router.include_router(import_packages_router)
router.include_router(dataset_setup_router)
router.include_router(dataset_catalog_router)
router.include_router(library_router)
# static paths (/coursework/dashboard, /coursework/calendar) must precede /coursework/{assignment_id}
router.include_router(dashboard_router)
router.include_router(assignments_router)
router.include_router(learning_router)
router.include_router(progress_router)
router.include_router(coursework_router)
router.include_router(coursework_ops_router)
