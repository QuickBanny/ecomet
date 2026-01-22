import logging
from contextlib import asynccontextmanager
from typing import Annotated

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from src.config.config import app_config, server_config
from src.database.database import AbstractDatabaseManager, PostgreSQLManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Create database manager instance - can be swapped for different implementations
postgres_db_manager: AbstractDatabaseManager = PostgreSQLManager()
# For testing: db_manager = MockDatabaseManager()


def get_db_manager() -> AbstractDatabaseManager:
    """Dependency to get database manager"""
    return postgres_db_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    await postgres_db_manager.init_pool()
    yield
    # Shutdown
    await postgres_db_manager.close_pool()


async def get_db_version(
    db_manager: Annotated[AbstractDatabaseManager, Depends(get_db_manager)]
):
    """Get database version with secure error handling"""
    try:
        result = await db_manager.execute_query("SELECT version()")
        return {"version": result}
    except HTTPException:
        # Re-raise HTTP exceptions (already logged)
        raise
    except Exception as e:
        # Log detailed error, return generic message
        logger.error(f"Database query failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


def register_routes(app: FastAPI):
    router = APIRouter(prefix="/api")
    router.add_api_route(path="/db_version", endpoint=get_db_version)
    app.include_router(router)


def create_app() -> FastAPI:
    app = FastAPI(title=app_config.title, lifespan=lifespan)
    register_routes(app)
    return app


app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "src.api.main:app",
        host=server_config.host,
        port=server_config.port,
        reload=True,
    )
