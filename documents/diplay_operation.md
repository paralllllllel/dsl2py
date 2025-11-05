## 重启服务
```bash
sudo systemctl restart dsl2py-api
sudo systemctl status dsl2py-api
```

## 填空题

```bash
curl -X POST http://localhost:8000/workflow/run-sync \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_path": "template.yml",
    "inputs": {
      "answer": "technologies",
      "count": "1",
      "imageurl": "https://oss8.lyced.com/pdf/20250929/7250813e-8170-4292-abc1-fea4a751dc40.jpg",
      "subject": "英语",
      "question": "Please discuss what the three digital ______ might be. (technology)"
    }
  }'
```
