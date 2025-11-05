#!/usr/bin/env python3
"""查询任务状态脚本"""

import requests
import time
import json
import sys

task_id = "18e25b8a-2c98-4c22-9503-23398408e36e"
base_url = "http://localhost:8000"

print(f"查询任务: {task_id}\n")

for i in range(60):
    try:
        response = requests.get(f"{base_url}/task/{task_id}")
        data = response.json()

        status = data.get('status')
        print(f"[{i+1}/60] 状态: {status}")

        if status == 'completed':
            print("\n" + "="*80)
            print("✅ 任务完成！")
            print("="*80)
            print("\n完整结果:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            sys.exit(0)
        elif status == 'failed':
            print("\n" + "="*80)
            print("❌ 任务失败！")
            print("="*80)
            print("\n错误信息:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            sys.exit(1)

        time.sleep(2)

    except Exception as e:
        print(f"查询出错: {e}")
        time.sleep(2)

print("\n任务超时")
sys.exit(1)
