from fastapi import APIRouter
from app.api import auth, users, employees, departments, tasks, intake, ai, agents, assignments, analytics, websockets, notifications, ml_analytics, reports, agent_workforce, multi_agent


api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(employees.router, prefix="/employees", tags=["employees"])
api_router.include_router(departments.router, prefix="/departments", tags=["departments"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(intake.router, prefix="/intake", tags=["intake"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(assignments.router, prefix="/assignments", tags=["assignments"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(websockets.router, tags=["websockets"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(ml_analytics.router, prefix="/ml", tags=["ml_analytics"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(agent_workforce.router, prefix="/workforce", tags=["workforce"])
api_router.include_router(multi_agent.router, prefix="/multi-agent", tags=["multi_agent"])
