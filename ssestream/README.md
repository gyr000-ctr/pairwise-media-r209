# ssestream

## 题面（可直接粘贴）

整块喂入能解析出 3 条事件，切成 1 字节喂入只剩 1 条，事件之间还会粘连。目标：任意切分下事件序列与整块解析逐元素相等；每字节扫描不超过 6 次；200 KB 输入时缓冲峰值不超过 4096 字节。三项须同时成立。验收：cd ssestream && python -m pytest tests -q

## 运行方式

```
cd ssestream && python -m pytest tests -q
```
