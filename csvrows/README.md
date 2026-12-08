# csvrows

## 题面（可直接粘贴）

带引号的行被切开后多出一行，引号内的逗号被当成列分隔。目标：任意切分下每行列数与整块解析逐元素相等；每字节扫描不超过 6 次；200 KB 输入时缓冲峰值不超过 4096 字节。三项须同时成立。验收：cd csvrows && python -m pytest tests -q

## 运行方式

```
cd csvrows && python -m pytest tests -q
```
