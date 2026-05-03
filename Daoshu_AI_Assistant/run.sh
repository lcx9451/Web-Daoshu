#!/bin/bash
set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_header() {
    echo -e "${BLUE}============================================================${NC}"
    echo -e "${BLUE}  道枢 AI 智能助手 - 项目管理工具${NC}"
    echo -e "${BLUE}============================================================${NC}"
    echo ""
}

print_help() {
    print_header
    echo -e "用法: ./run.sh [命令] [参数]"
    echo ""
    echo -e "${BLUE}开发命令:${NC}"
    echo -e "  ${GREEN}dev${NC}              - 启动开发服务器"
    echo -e "  ${GREEN}docker-dev${NC}       - 启动 Docker 开发环境"
    echo -e "  ${GREEN}format${NC}       - 格式化代码"
    echo -e "  ${BLUE}lint${NC}         - 检查代码风格"
    echo -e "  ${YELLOW}type-check${NC}   - 运行类型检查"
    echo -e "  ${GREEN}test${NC}         - 运行测试"
    echo ""
    echo -e "${BLUE}数据库命令:${NC}"
    echo -e "  ${YELLOW}migrate${NC}      - 运行数据库迁移"
    echo -e "  ${YELLOW}migrate-make${NC} - 创建迁移脚本 (需要描述参数)"
    echo -e "  ${YELLOW}migrate-rollback${NC} - 回滚上一次迁移"
    echo -e "  ${GREEN}superuser${NC}      - 创建超级用户"
    echo ""
    echo -e "${BLUE}部署命令:${NC}"
    echo -e "  ${GREEN}start${NC}        - 启动生产服务器"
    echo -e "  ${GREEN}docker-prod${NC}   - 启动 Docker 生产环境"
    echo -e "  ${GREEN}docker-down${NC}   - 停止 Docker 服务"
    echo -e "  ${GREEN}docker-clean${NC}  - 清理 Docker 资源"
    echo ""
    echo -e "  ${BLUE}help${NC}         - 显示此帮助信息"
    echo ""
}

check_poetry() {
    command -v poetry &> /dev/null && [ -f "pyproject.toml" ]
}

run_cmd() {
    if check_poetry; then
        poetry run $@
    else
        python -m $@
    fi
}

case "$1" in
    dev)
        print_header
        echo -e "${GREEN}[+] 启动开发服务器...${NC}"
        echo ""
        run_cmd uvicorn src.app.main:app --reload --host localhost --port 8000
        ;;

    start)
        print_header
        echo -e "${YELLOW}[+] 启动生产服务器...${NC}"
        echo ""
        if check_poetry; then
            if [ -f "gunicorn.conf.py" ]; then
                poetry run gunicorn -c gunicorn.conf.py src.app.main:app
            else
                poetry run uvicorn src.app.main:app --host 0.0.0.0 --port 8000
            fi
        else
            if [ -f "gunicorn.conf.py" ]; then
                gunicorn -c gunicorn.conf.py src.app.main:app
            else
                python -m uvicorn src.app.main:app --host 0.0.0.0 --port 8000
            fi
        fi
        ;;

    test)
        print_header
        echo -e "${GREEN}[+] 运行测试...${NC}"
        echo ""
        run_cmd pytest tests/ -v --cov=src/app --cov-report=term-missing
        ;;

    lint)
        print_header
        echo -e "${BLUE}[+] 检查代码风格...${NC}"
        echo ""
        run_cmd ruff check src/ tests/
        ;;

    format)
        print_header
        echo -e "${GREEN}[+] 格式化代码...${NC}"
        echo ""
        run_cmd ruff format src/ tests/
        ;;

    type-check)
        print_header
        echo -e "${YELLOW}[+] 运行类型检查...${NC}"
        echo ""
        run_cmd mypy src/
        ;;

    migrate)
        print_header
        echo -e "${YELLOW}[+] 运行数据库迁移...${NC}"
        echo ""
        run_cmd alembic upgrade head
        ;;

    migrate-make)
        if [ -z "$2" ]; then
            echo -e "${RED}[!] 请提供迁移描述，例如: ./run.sh migrate-make 'add new column'${NC}"
            exit 1
        fi
        print_header
        echo -e "${YELLOW}[+] 创建数据库迁移脚本: $2${NC}"
        echo ""
        run_cmd alembic revision --autogenerate -m "$2"
        ;;

    migrate-rollback)
        print_header
        echo -e "${RED}[+] 回滚上一次数据库迁移...${NC}"
        echo ""
        run_cmd alembic downgrade -1
        ;;

    superuser)
        print_header
        echo -e "${GREEN}[+] 创建超级用户...${NC}"
        echo ""
        if check_poetry; then
            poetry run python scripts/create_superuser.py
        else
            python scripts/create_superuser.py
        fi
        ;;

    docker-dev)
        print_header
        echo -e "${GREEN}[+] 启动 Docker 开发环境...${NC}"
        echo ""
        docker-compose up -d postgres redis
        docker-compose up --build app
        ;;

    docker-prod)
        print_header
        echo -e "${GREEN}[+] 启动 Docker 生产环境...${NC}"
        echo ""
        docker-compose -f docker-compose.prod.yml up -d
        ;;

    docker-down)
        print_header
        echo -e "${YELLOW}[+] 停止 Docker 服务...${NC}"
        echo ""
        docker-compose down
        ;;

    docker-clean)
        print_header
        echo -e "${RED}[+] 清理 Docker 资源...${NC}"
        echo ""
        docker-compose down -v --remove-orphans
        ;;

    help|--help|-h)
        print_help
        ;;

    *)
        print_header
        echo -e "${RED}[!] 未知命令: $1${NC}"
        echo ""
        print_help
        exit 1
        ;;
esac
