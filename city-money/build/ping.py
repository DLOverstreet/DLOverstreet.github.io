"""Tell Bing and other search engines that use IndexNow about new pages. Usage: python3 ping.py slug [slug ...]"""
import json, sys, urllib.request
B = "https://dloverstreet.github.io/city-money/"; K = "7c1e94d2b05f4a6e8d3f6a1b9c20e57d"
d = {"host": "dloverstreet.github.io", "key": K, "keyLocation": B + K + ".txt", "urlList": [B] + [B + s + "/" for s in sys.argv[1:]]}
q = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps(d).encode(), {"Content-Type": "application/json; charset=utf-8"})
print("IndexNow:", urllib.request.urlopen(q, timeout=30).status)
