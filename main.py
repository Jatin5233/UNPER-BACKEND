from fastapi import FastAPI
from routes.login import router as login_router
from routes.ai import router as ai_router
from routes.review import router as review_router
from routes import dashboard
from routes import state_dashboard
from routes.migration_workflow import router as migration_workflow_router
from routes import anomaly_analysis
from routes import polling_station
from routes import ero_dashboard


app = FastAPI()
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite dev server
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(login_router, prefix="/auth", tags=["Auth"])
app.include_router(ai_router, prefix="/ai", tags=["AI"])
app.include_router(review_router, prefix="/review", tags=["Review"])
app.include_router(dashboard.router)
app.include_router(state_dashboard.router)
app.include_router(migration_workflow_router)
app.include_router(anomaly_analysis.router)
app.include_router(polling_station.router)
app.include_router(ero_dashboard.router)

@app.get("/")
def root():
    return {"status": "Backend running"}
