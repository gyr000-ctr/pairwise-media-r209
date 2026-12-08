# lenframe

## 题面（可直接粘贴）

长度前缀帧被切开后多解出一帧，负载长度对不上时还会读到下一帧。目标：任意切分下帧集合与整块解析逐元素相等；每字节扫描不超过 6 次；200 KB 输入时缓冲峰值不超过 4096 字节。三项须同时成立。验收：cd lenframe && python -m pytest tests -q

## 运行方式

```
cd lenframe && python -m pytest tests -q
```
