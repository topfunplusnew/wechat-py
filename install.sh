
#!/bin/bash

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否已经存在目录
if [ -d "wechat-enterprise" ]; then
    print_warning "目录 wechat-enterprise 已存在，是否删除并重新拉取？(y/n)"
    read -r confirm
    if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
        rm -rf wechat-enterprise
        print_info "已删除现有目录"
    else
        print_info "跳过代码拉取，使用现有目录"
        cd wechat-enterprise
    fi
fi

# 拉取代码
if [ ! -d "wechat-enterprise" ]; then
    print_info "开始从仓库拉取代码..."
    git clone https://gitlab.topfunplus.online/github-projects/wechat-enterprise
    if [ $? -eq 0 ]; then
        print_success "代码拉取成功"
        cd wechat-enterprise
    else
        print_error "代码拉取失败，请检查网络连接和仓库地址"
        exit 1
    fi
fi

# 配置环境变量
print_info "开始配置环境变量..."
echo ""
echo "=================================================="
echo "          企业微信应用配置向导"
echo "=================================================="
echo ""

# 创建 .env 文件
ENV_FILE=".env"

# 通用配置
echo "🔧 配置通用设置"
echo ""

read -p "请输入通用应用的企业微信Token: " WECHAT_COMMON_TOKEN
read -p "请输入通用应用的加密密钥(EncodingAESKey): " WECHAT_COMMON_ENCODING_AES_KEY
read -p "请输入企业微信的CorpId: " WECHAT_COMMON_CORP_ID
read -p "请输入通用应用的Secret: " COMMON_SECRECT
read -p "请输入通用应用的AgentId: " COMMON_AGENT_ID
read -p "请输入Webhook地址(Make.com): " WEBHOOK_COMMON_ADDRESS


# 写入 .env 文件
print_info "正在生成 .env 配置文件..."

cat > "$ENV_FILE" << EOF
# 通用配置
WEBHOOK_COMMON_ADDRESS=$WEBHOOK_COMMON_ADDRESS
WECHAT_COMMON_TOKEN=$WECHAT_COMMON_TOKEN
WECHAT_COMMON_ENCODING_AES_KEY=$WECHAT_COMMON_ENCODING_AES_KEY
WECHAT_COMMON_CORP_ID=$WECHAT_COMMON_CORP_ID
COMMON_SECRECT=$COMMON_SECRECT
COMMON_AGENT_ID=$COMMON_AGENT_ID
EOF

print_success "环境变量配置完成"
echo ""

# 显示配置摘要
print_info "配置摘要:"
echo "- CorpId: $WECHAT_COMMON_CORP_ID"
echo "- Webhook地址: $WEBHOOK_COMMON_ADDRESS"
echo ""

# 确认是否继续构建
print_warning "是否继续构建并运行Docker容器？(y/n)"
read -r build_confirm
if [ "$build_confirm" != "y" ] && [ "$build_confirm" != "Y" ]; then
    print_info "配置已保存到 .env 文件，您可以稍后手动构建Docker镜像"
    exit 0
fi

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    print_error "Docker未安装，请先安装Docker"
    exit 1
fi

# 停止并删除现有容器
print_info "清理现有容器..."
sudo docker stop wechat-enterprise 2>/dev/null || true
sudo docker rm wechat-enterprise 2>/dev/null || true

# 构建Docker镜像
print_info "开始构建Docker镜像..."
sudo docker build -t wechat-enterprise .

if [ $? -eq 0 ]; then
    print_success "Docker镜像构建成功"
else
    print_error "Docker镜像构建失败"
    exit 1
fi

# 运行Docker容器
print_info "启动Docker容器..."
sudo docker run -d \
    -p 6099:11500 \
    --name wechat-enterprise \
    --restart unless-stopped \
    wechat-enterprise

if [ $? -eq 0 ]; then
    print_success "服务启动成功！"
    echo ""
    echo "=================================================="
    echo "             🎉 部署完成！"
    echo "=================================================="
    echo ""
    echo "✅ 服务状态: 运行中"
    echo "🌐 访问地址: http://localhost:6099"
    echo "🔌 服务端口: 6099 (映射容器内部端口 11500)"
    echo "📝 日志查看: sudo docker logs -f wechat-enterprise"
    echo "🔄 重启服务: sudo docker restart wechat-enterprise"
    echo "⏹️  停止服务: sudo docker stop wechat-enterprise"
    echo ""
    echo "📋 企业微信回调地址配置:"
    echo "- 通用应用: http://your-domain:6099/common/wechat"
    echo ""
    print_warning "请确保在服务器安全组中开放6099端口，否则外部无法访问服务"
    echo ""
else
    print_error "容器启动失败"
    exit 1
fi