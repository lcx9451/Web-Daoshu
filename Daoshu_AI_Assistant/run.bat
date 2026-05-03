@echo off
REM 道枢 AI 智能助手 - 项目管理脚本 (Windows)

echo.
echo ============================================================
echo   道枢 AI 智能助手 - 项目管理工具
echo ============================================================
echo.

if "%1"=="dev" (
    echo [+] 启动开发服务器...
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run uvicorn src.app.main:app --reload --host localhost --port 8000
        ) else (
            python -m uvicorn src.app.main:app --reload --host localhost --port 8000
        )
    ) || (
        python -m uvicorn src.app.main:app --reload --host localhost --port 8000
    )
) else if "%1"=="start" (
    echo [+] 启动生产服务器...
    echo.
    if exist gunicorn.conf.py (
        call :check_poetry && (
            if exist pyproject.toml (
                poetry run gunicorn -c gunicorn.conf.py src.app.main:app
            ) else (
                gunicorn -c gunicorn.conf.py src.app.main:app
            )
        ) || (
            gunicorn -c gunicorn.conf.py src.app.main:app
        )
    ) else (
        call :check_poetry && (
            if exist pyproject.toml (
                poetry run uvicorn src.app.main:app --host 0.0.0.0 --port 8000
            ) else (
                python -m uvicorn src.app.main:app --host 0.0.0.0 --port 8000
            )
        ) || (
            python -m uvicorn src.app.main:app --host 0.0.0.0 --port 8000
        )
    )
) else if "%1"=="test" (
    echo [+] 运行测试...
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run pytest tests/ -v --cov=src/app --cov-report=term-missing
        ) else (
            python -m pytest tests/ -v --cov=src/app --cov-report=term-missing
        )
    ) || (
        python -m pytest tests/ -v --cov=src/app --cov-report=term-missing
    )
) else if "%1"=="lint" (
    echo [+] 检查代码风格...
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run ruff check src/ tests/
        ) else (
            python -m ruff check src/ tests/
        )
    ) || (
        python -m ruff check src/ tests/
    )
) else if "%1"=="format" (
    echo [+] 格式化代码...
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run ruff format src/ tests/
        ) else (
            python -m ruff format src/ tests/
        )
    ) || (
        python -m ruff format src/ tests/
    )
) else if "%1"=="type-check" (
    echo [+] 运行类型检查...
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run mypy src/
        ) else (
            python -m mypy src/
        )
    ) || (
        python -m mypy src/
    )
) else if "%1"=="migrate" (
    echo [+] 运行数据库迁移...
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run alembic upgrade head
        ) else (
            python -m alembic upgrade head
        )
    ) || (
        python -m alembic upgrade head
    )
) else if "%1"=="migrate-make" (
    if "%2"=="" (
        echo [!] 请提供迁移描述，例如: run.bat migrate-make "add new column"
        exit /b 1
    )
    echo [+] 创建数据库迁移脚本: %2
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run alembic revision --autogenerate -m "%2"
        ) else (
            python -m alembic revision --autogenerate -m "%2"
        )
    ) || (
        python -m alembic revision --autogenerate -m "%2"
    )
) else if "%1"=="migrate-rollback" (
    echo [+] 回滚上一次数据库迁移...
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run alembic downgrade -1
        ) else (
            python -m alembic downgrade -1
        )
    ) || (
        python -m alembic downgrade -1
    )
) else if "%1"=="superuser" (
    echo [+] 创建超级用户...
    echo.
    call :check_poetry && (
        if exist pyproject.toml (
            poetry run python scripts/create_superuser.py
        ) else (
            python scripts/create_superuser.py
        )
    ) || (
        python scripts/create_superuser.py
    )
) else if "%1"=="docker-dev" (
    echo [+] 启动 Docker 开发环境...
    echo.
    docker-compose up -d postgres redis
    docker-compose up --build app
) else if "%1"=="docker-prod" (
    echo [+] 启动 Docker 生产环境...
    echo.
    docker-compose -f docker-compose.prod.yml up -d
) else if "%1"=="docker-down" (
    echo [+] 停止 Docker 服务...
    echo.
    docker-compose down
) else if "%1"=="docker-clean" (
    echo [+] 清理 Docker 资源...
    echo.
    docker-compose down -v --remove-orphans
) else if "%1"=="help" (
    call :print_help
) else if "%1"=="" (
    call :print_help
) else (
    echo [!] 未知命令: %1
    echo.
    call :print_help
)

exit /b 0

:check_poetry
    poetry --version >nul 2>&1
    exit /b %errorlevel%

:print_help
    echo 用法: run.bat [命令] [参数]
    echo.
    echo 开发命令:
    echo   dev              - 启动开发服务器
    echo   docker-dev       - 启动 Docker 开发环境
    echo   format           - 格式化代码
    echo   lint             - 检查代码风格
    echo   type-check       - 运行类型检查
    echo   test             - 运行测试
    echo.
    echo 数据库命令:
    echo   migrate          - 运行数据库迁移
    echo   migrate-make     - 创建迁移脚本 (需要描述参数)
    echo   migrate-rollback - 回滚上一次迁移
    echo   superuser        - 创建超级用户
    echo.
    echo 部署命令:
    echo   start            - 启动生产服务器
    echo   docker-prod      - 启动 Docker 生产环境
    echo   docker-down      - 停止 Docker 服务
    echo   docker-clean     - 清理 Docker 资源
    echo.
    echo   help             - 显示此帮助信息
    exit /b 0
