# 结算故障实验

[读事件时间线与判定依据](../../../../../docs/工程专题/服务端多进程与故障恢复实测.md) · [回到服务端底层架构](../../../../../mds/3.研发能力/3.2.1.服务端底层架构.md)

从仓库根目录用 Linux 容器运行。构建需要下载 Ubuntu 软件包。测试进程只使用容器内的临时目录，不需传入数据库地址。

```bash
docker build -t settlement-lab 'code/gamedevmind/3.研发能力/3.2.1.服务端底层架构/settlement_recovery'
docker run --rm --network none -e LAB_REVISION="$(git rev-parse HEAD)" settlement-lab > settlement.json
```

本机已有 Ubuntu 24.04、PostgreSQL 16、Redis 7、python3-redis 与 python3-psycopg2 时，也可用普通用户直接运行。

```bash
export PG_BINDIR=/usr/lib/postgresql/16/bin
LAB_REVISION="$(git rev-parse HEAD)" /usr/bin/python3 'code/gamedevmind/3.研发能力/3.2.1.服务端底层架构/settlement_recovery/run.py' --output settlement.json
```

先看退出码，再读 JSON。只有 [verify.py](verify.py) 校验通过才输出完整记录。运行前保持工作树干净，提交号来自调用方。容器退出即移除，镜像可复用。本机模式由 [run.py](run.py) 在私有目录启动空库和两份 Redis，关闭自己启动的子进程后清理目录。强行终止外层脚本可能留下临时进程，优先使用容器。

[workers.py](workers.py) 的网关、房间、投递、消费和查榜都是按次启动的短进程。实验固定单人、单钱包、两笔奖励，仅适合研究提交边界和重复投递。不要将故障开关或无鉴权的测试库移入线上服务。
