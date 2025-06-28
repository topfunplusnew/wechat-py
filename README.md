# Echo Enterprise - 企业微信应用平台

## 项目简介

Echo Enterprise 是一个中间件层，用于处理企业微信应用消息，并返回响应结果。

## Docker 部署

### 构建镜像

使用以下命令构建 Docker 镜像：

```shell
docker build -t wechat-enterprise .
```

### 运行容器

启动指定业务模块的服务：

```shell
docker run -p 8000:11500 wechat-enterprise [financial|sale|produce|purchase]
```

**业务模块说明：**

- `financial` - 财务业务模块
- `sale` - 销售业务模块
- `produce` - 生产业务模块
- `purchase` - 采购业务模块

**端口映射：**

- 宿主机端口：`8000`
- 容器内部端口：`11500`

### 使用示例

启动采购业务模块：

```shell
docker run -p 8000:11500 wechat-enterprise purchase
```

启动后，可通过 `http://localhost:8000` 访问应用服务。

自建注意：
在配置好Token AesKey等之后，还需要配置一个可信IP，否则无法调用企业微信的API，会报错