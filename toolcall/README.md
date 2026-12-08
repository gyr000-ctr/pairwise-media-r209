# toolcall

## 题面（可直接粘贴）

工具调用参数被切成两半后，解析出的参数个数少一个，字符串参数还会截断。目标：任意切分下参数序列与整块解析逐元素相等；每字节扫描不超过 6 次；200 KB 输入时缓冲峰值不超过 4096 字节。三项须同时成立。验收：cd toolcall && python -m pytest tests -q

## 运行方式

```
cd toolcall && python -m pytest tests -q
```
