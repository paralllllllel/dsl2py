# DSL2Py

轻量级工作流引擎，将 YAML DSL 转换为可执行的 Python 工作流。

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 运行工作流
python main.py template.yml
```

### API 调用

```python
from main import DSL2Py

result = DSL2Py.quick_run(
    yaml_path='template.yml',
    inputs={
        'answer': '',
        'subject': '',
        'question': ''
    }
)
```

## 配置

复制 `config.ini.example` 为 `config.ini`，填入你的 API 密钥：

```ini
[dashscope]
api_key = your-api-key-here
base_url = https://dashscope.aliyuncs.com/compatible-mode/v1
model = qwen-max-latest

[workflow]
default_workflow = template.yml
```

## 支持的节点

- **Start** - 工作流入口
- **End** - 工作流出口
- **LLM** - 调用大语言模型（支持文本和视觉）
- **Judge** - 条件路由
- **VariableHandle** - 变量处理
- **Script** - 执行 Python 脚本

## 文档

- `DESIGN.md` - 设计方案
- `API_GUIDE.md` - API 使用指南
- `todo.md` - 开发计划
- `DEPLOY_DOCKER.md` - Docker 部署方案
