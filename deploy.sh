#!/bin/bash

# DSL2Py Docker 一键部署脚本
# HTTPS: 443 (Caddy 自动证书), HTTP: 80, 后端端口: 5105, 数据库端口: 5432

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

info() { echo -e "${BLUE}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

show_help() {
    echo "DSL2Py Docker 部署脚本"
    echo ""
    echo "用法: $0 [命令]"
    echo ""
    echo "命令:"
    echo "  start     构建并启动所有服务 (默认)"
    echo "  stop      停止所有服务"
    echo "  restart   重启所有服务"
    echo "  rebuild   重新构建并启动"
    echo "  logs      查看日志"
    echo "  status    查看服务状态"
    echo "  clean     清理容器、镜像和数据卷"
    echo "  help      显示此帮助信息"
}

get_compose_cmd() {
    if docker compose version &> /dev/null; then
        echo "docker compose"
    elif command -v docker-compose &> /dev/null; then
        echo "docker-compose"
    else
        error "Docker Compose 未安装，请先安装 Docker Compose"
    fi
}

check_dependencies() {
    info "检查依赖..."

    if ! command -v docker &> /dev/null; then
        error "Docker 未安装，请先安装 Docker"
    fi

    get_compose_cmd > /dev/null

    if [ ! -f ".env" ]; then
        warn ".env 文件不存在，正在从 .env.example 生成默认模板"
        cp .env.example .env
        warn "请编辑 .env 并填写 DASHSCOPE_API_KEY 后再启动"
    fi

    success "依赖检查通过"
}

backend_has_changes() {
    if git -C "$SCRIPT_DIR" diff --name-only 2>/dev/null | grep -Eq "^(backend/|requirements.txt|alembic/|docker/Dockerfile.backend|docker-compose.yml)"; then
        return 0
    fi
    if git -C "$SCRIPT_DIR" diff --name-only --cached 2>/dev/null | grep -Eq "^(backend/|requirements.txt|alembic/|docker/Dockerfile.backend|docker-compose.yml)"; then
        return 0
    fi
    return 1
}

start_services() {
    check_dependencies
    COMPOSE_CMD=$(get_compose_cmd)

    if backend_has_changes; then
        info "检测到后端相关变更，强制重编译 backend..."
        DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 $COMPOSE_CMD build --no-cache backend
    else
        info "后端无代码改动，使用构建缓存"
    fi

    info "构建并启动所有服务..."
    DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 $COMPOSE_CMD up -d --build

    info "等待服务启动..."
    sleep 5
    check_status

    DOMAIN="${DOMAIN:-www.agentworkflow.44thsunset.com}"
    BACKEND_PORT="${BACKEND_PORT:-5105}"
    POSTGRES_HOST_PORT="${POSTGRES_HOST_PORT:-5432}"

    echo ""
    echo "=========================================="
    success "部署完成"
    echo "=========================================="
    echo -e "站点地址: ${GREEN}https://${DOMAIN}/${NC}"
    echo -e "后端文档: ${GREEN}https://${DOMAIN}/docs${NC}"
    echo -e "后端健康: ${GREEN}https://${DOMAIN}/health${NC}"
    echo -e "后端直连: ${GREEN}http://localhost:${BACKEND_PORT}/docs${NC}"
    echo -e "数据库端口: ${GREEN}${POSTGRES_HOST_PORT}${NC}"
    echo "=========================================="
}

stop_services() {
    COMPOSE_CMD=$(get_compose_cmd)
    info "停止服务..."
    $COMPOSE_CMD down
    success "服务已停止"
}

restart_services() {
    COMPOSE_CMD=$(get_compose_cmd)
    info "重启服务..."
    $COMPOSE_CMD restart
    success "服务已重启"
}

rebuild_services() {
    COMPOSE_CMD=$(get_compose_cmd)
    info "停止旧服务..."
    $COMPOSE_CMD down
    info "强制重建 backend..."
    DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 $COMPOSE_CMD build --no-cache backend
    info "重建并启动全部服务..."
    DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 $COMPOSE_CMD up -d --build --force-recreate
    success "重新构建完成"
    check_status
}

show_logs() {
    COMPOSE_CMD=$(get_compose_cmd)
    $COMPOSE_CMD logs -f
}

check_status() {
    COMPOSE_CMD=$(get_compose_cmd)
    echo ""
    info "服务状态:"
    $COMPOSE_CMD ps
}

clean_all() {
    COMPOSE_CMD=$(get_compose_cmd)
    warn "即将删除容器、镜像、数据卷（包括 PostgreSQL 数据）..."
    read -r -p "确定要继续吗? (y/N): " confirm
    if [[ "$confirm" =~ ^[Yy]$ ]]; then
        info "执行清理..."
        $COMPOSE_CMD down -v --rmi all
        success "清理完成"
    else
        info "已取消"
    fi
}

main() {
    case "${1:-start}" in
        start)
            start_services
            ;;
        stop)
            stop_services
            ;;
        restart)
            restart_services
            ;;
        rebuild)
            rebuild_services
            ;;
        logs)
            show_logs
            ;;
        status)
            check_status
            ;;
        clean)
            clean_all
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            error "未知命令: $1\n运行 '$0 help' 查看帮助"
            ;;
    esac
}

main "$@"
