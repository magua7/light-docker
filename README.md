# 净光物联城市光污染多模态感知监测与智能评级系统 Docker 版

这个目录是纯 Docker 部署目录。

这里不再使用 Windows `bat` 启动脚本，统一使用：

```bash
docker compose up -d --build
```

这样做的目的很直接：

- 启动方式只有一套，不会和本机开发脚本混淆
- Windows 和 Linux 都能用同样的部署命令
- 更适合后续上云和服务器环境维护

## 目录说明

- `backend/`：FastAPI 后端
- `frontend/`：Vue 前端，构建后由 Nginx 提供静态页面
- `backend/model_assets/light_inspector/`：真实模型资源目录
- `backend/data/`：中心认证库、用户业务库、上传文件和报告的持久化目录
- `docker-compose.yml`：统一编排入口

## 运行前准备

请先确认这些模型资源已经放在：

`backend/model_assets/light_inspector/`

至少包括：

- `best2.pt`
- `score_light.tif`
- `score_land.tif`
- `cover_huan1.tif`
- `广告牌.txt`
- `上射光.txt`
- `路灯.txt`
- `车灯.txt`

注意：`.pt`、`.tif`、`.onnx`、`.pth`、`.engine` 等模型和栅格大文件不会提交到 GitHub。部署到服务器时，请手动放回 `backend/model_assets/light_inspector/`。

## 启动

在当前目录执行：

```bash
docker compose up -d --build
```

## 停止

```bash
docker compose down
```

## 访问地址

- 前端：`http://127.0.0.1:5173`
- 后端健康检查：`http://127.0.0.1:8000/api/health`

## 持久化说明

- 中心认证库：`backend/data/auth/auth.db`
- 用户业务库：`backend/data/users/<user_uuid>/app.db`
- 用户上传目录：`backend/data/users/<user_uuid>/uploads/`
- 用户报告目录：`backend/data/users/<user_uuid>/reports/`
- 模型资源：通过本地目录挂载到后端容器，不打进镜像

## 环境变量

可选环境变量示例见：

- `.env.example`

默认不改也可以启动，但正式部署时建议设置：

- `JWT_SECRET_KEY`

## 说明

- 前端容器使用 Nginx 提供静态文件
- `/api` 和 `/uploads` 会被反向代理到后端容器
- 后端容器使用 `uvicorn app.main:app --host 0.0.0.0 --port 8000`
- 这套目录的目标是“部署”，不是“本机脚本开发”
