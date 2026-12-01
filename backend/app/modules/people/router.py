"""People management API: users, students, faculty, trainers, officers, heads, roles, imports."""

from fastapi import APIRouter

from app.modules.people import imports, roles, staff, students

router = APIRouter()
router.include_router(staff.router)
router.include_router(students.router)
router.include_router(roles.router)
router.include_router(imports.router)
