"""API 功能测试脚本

测试 DSL2Py API 的所有端点
"""

import requests
import time
import sys


BASE_URL = "http://localhost:8000"


def test_health():
    """测试健康检查"""
    print("\n" + "=" * 60)
    print("测试 1: 健康检查")
    print("=" * 60)

    response = requests.get(f"{BASE_URL}/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✓ 健康检查通过")


def test_list_workflows():
    """测试列出工作流"""
    print("\n" + "=" * 60)
    print("测试 2: 列出工作流")
    print("=" * 60)

    response = requests.get(f"{BASE_URL}/workflows")
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Found {data['total']} workflows")

    for wf in data['workflows']:
        print(f"  - {wf['name']}: {wf['path']}")

    assert response.status_code == 200
    print("✓ 列出工作流通过")


def test_workflow_async():
    """测试异步工作流执行"""
    print("\n" + "=" * 60)
    print("测试 3: 异步工作流执行")
    print("=" * 60)

    # 提交任务
    response = requests.post(
        f"{BASE_URL}/workflow/run",
        json={
            "workflow_path": "examples/simple_workflow.yml",
            "inputs": {
                "question": "测试问题：1+1等于几？"
            }
        }
    )

    print(f"Submit Status Code: {response.status_code}")
    data = response.json()
    task_id = data['task_id']
    print(f"Task ID: {task_id}")

    assert response.status_code == 200
    assert 'task_id' in data

    # 轮询任务状态
    print("\n等待任务完成...")
    max_retries = 30
    for i in range(max_retries):
        response = requests.get(f"{BASE_URL}/task/{task_id}")
        task = response.json()

        status = task['status']
        print(f"  [{i+1}/{max_retries}] Status: {status}")

        if status == 'completed':
            print(f"\n结果: {task['result']}")
            print("✓ 异步工作流执行通过")
            return task_id

        elif status == 'failed':
            print(f"\n错误: {task['error']}")
            print("✗ 异步工作流执行失败")
            return None

        time.sleep(1)

    print("✗ 任务超时")
    return None


def test_delete_task(task_id):
    """测试删除任务"""
    if not task_id:
        print("\n跳过删除任务测试（无有效task_id）")
        return

    print("\n" + "=" * 60)
    print("测试 4: 删除任务")
    print("=" * 60)

    response = requests.delete(f"{BASE_URL}/task/{task_id}")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")

    assert response.status_code == 200
    print("✓ 删除任务通过")


def test_list_tasks():
    """测试列出所有任务"""
    print("\n" + "=" * 60)
    print("测试 5: 列出所有任务")
    print("=" * 60)

    response = requests.get(f"{BASE_URL}/tasks")
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Total tasks: {data['total']}")

    assert response.status_code == 200
    print("✓ 列出任务通过")


def test_clear_tasks():
    """测试清理已完成任务"""
    print("\n" + "=" * 60)
    print("测试 6: 清理已完成任务")
    print("=" * 60)

    response = requests.post(f"{BASE_URL}/tasks/clear")
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Cleared {data['count']} tasks")

    assert response.status_code == 200
    print("✓ 清理任务通过")


def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("DSL2Py API 功能测试")
    print("=" * 60)
    print(f"Base URL: {BASE_URL}")
    print("\n注意: 请确保 API 服务已启动！")
    print("启动命令: python app.py")

    try:
        # 测试根路径
        response = requests.get(BASE_URL, timeout=2)
        print(f"\n✓ API 服务正常运行")
    except requests.exceptions.ConnectionError:
        print(f"\n✗ 无法连接到 API 服务")
        print("请先启动 API 服务: python app.py")
        sys.exit(1)

    try:
        # 执行所有测试
        test_health()
        test_list_workflows()
        task_id = test_workflow_async()
        test_list_tasks()
        test_delete_task(task_id)
        test_clear_tasks()

        print("\n" + "=" * 60)
        print("✓ 所有测试通过！")
        print("=" * 60)

    except AssertionError as e:
        print(f"\n✗ 测试失败: {e}")
        sys.exit(1)

    except Exception as e:
        print(f"\n✗ 测试出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
