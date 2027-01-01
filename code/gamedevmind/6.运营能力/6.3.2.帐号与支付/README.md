# 换号后的订单与权益核对

[登录与支付专题](../../../../docs/工程专题/登录与支付.md#换号后补查一笔订单) · [支付与变现](../../../../mds/6.运营能力/6.3.2.帐号与支付.md) · [双帐号演练](checkout/checkout.py) · [并发和错账测试](checkout/test_checkout.py)

在完整仓库的当前目录使用 Python 3.11 或更高版本。脚本复用[模拟渠道和单库发放](../../../artile-sample-code/06-operations/06-payment/payment_verify.py)，仅写临时目录，无需安装依赖。

```bash
cd checkout
python checkout.py
python -m unittest test_checkout -v
```

第一次建单后丢弃响应。重开连接，用同一购买意图查回原单。切换到 U2 后触发客服补查，再送付款通知。两次都返回已发货，只有 A 服 R1 的钱包增加 10。测试另用两个连接同时提交，并刻意把钱包移到错误角色，检查按角色核账能否发现异常。

演练使用固定测试身份、单台设备和模拟账单。未执行真实渠道登录、扣款、退款或跨库发放。角色核账假设期初为零、期间没有其他资产变动。
