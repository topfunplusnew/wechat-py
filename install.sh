bash <(curl -sSL https://linuxmirrors.cn/docker.sh)
echo "1panel面板，及Docker 安装成功，正在检查是否正常启动"
echo sudo docker ps 
echo "开始从仓库拉取代码"
git clone https://gitlab.topfunplus.online/github-projects/wechat-enterprise
echo "代码拉取成功，开始构建Docker镜像"
cd wechat-enterprise
docker build -t wechat-enterprise .
docker run -d -p 6099:6099 --name wechat-enterprise wechat-enterprise
echo "服务运行成功，运行在6099端口，请于购买服务器的平台的安全组放行6099端口，否则会影响服务器的正常访问"