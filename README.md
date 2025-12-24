在脚本运行期间为防止熄屏导致中断可以运行
```
caffeinate &
```
然后在后面检查无误后停止
```
killall caffeinate
```

过程中可以检查进度
```
ls -lh /Users/a86198/Desktop/getVideoScript/output/
```