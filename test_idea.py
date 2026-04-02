#!/usr/bin/env python3
"""
测试 IdeaNavigator API - 使用系统验证商业目标
"""

import requests
import json

BASE_URL = "http://localhost:8000/api"

def test_api():
    # 1. 检查根节点
    print("=" * 60)
    print("1. 检查服务状态")
    print("=" * 60)
    
    try:
        resp = requests.get("http://localhost:8000/")
        print(f"服务状态: {resp.json()}")
    except Exception as e:
        print(f"连接失败: {e}")
        return
    
    # 2. 检查 LLM 状态
    print("\n" + "=" * 60)
    print("2. 检查 LLM 服务状态")
    print("=" * 60)
    
    resp = requests.get(f"{BASE_URL}/llm/status")
    llm_status = resp.json()
    print(f"LLM 状态: {json.dumps(llm_status, indent=2, ensure_ascii=False)}")
    
    # 3. 创建想法
    print("\n" + "=" * 60)
    print("3. 创建商业目标想法")
    print("=" * 60)
    
    idea_text = """
    利用IdeaNavigator系统，在三个月内赚取100万元人民币。
    
    计划：将这个AI驱动的想法验证和执行规划系统商业化，
    面向创业者、产品经理、独立开发者销售SaaS订阅服务或企业license。
    
    目标用户：
    - 创业者：验证商业想法，避免踩坑
    - 产品经理：评估需求可行性
    - 独立开发者：决定 Side Project 做不做
    - 团队负责人：项目规划，风险识别
    """
    
    resp = requests.post(
        f"{BASE_URL}/ideas",
        json={"raw_text": idea_text}
    )
    
    if resp.status_code == 200:
        idea = resp.json()
        idea_id = idea["id"]
        print(f"创建成功! ID: {idea_id}")
        print(f"状态: {idea['status']}")
        
        # 4. 验证想法
        print("\n" + "=" * 60)
        print("4. 验证想法 (6维度分析)")
        print("=" * 60)
        
        resp = requests.post(f"{BASE_URL}/ideas/{idea_id}/validate")
        if resp.status_code == 200:
            validation = resp.json()
            print(f"验证结果: {json.dumps(validation, indent=2, ensure_ascii=False)}")
        else:
            print(f"验证失败: {resp.text}")
        
        # 5. 使用 LLM 深度分析
        print("\n" + "=" * 60)
        print("5. LLM 深度分析 (苏格拉底式追问)")
        print("=" * 60)
        
        resp = requests.post(
            f"{BASE_URL}/llm/deep-analyze",
            json={"idea_text": idea_text}
        )
        
        if resp.status_code == 200:
            analysis = resp.json()
            if analysis.get("success"):
                data = analysis["data"]
                print(f"清晰度评分: {data.get('clarity_score', 'N/A')}/100")
                print(f"\n追问问题:")
                for q in data.get("followup_questions", []):
                    print(f"  - {q}")
                print(f"\n建议:")
                for r in data.get("recommendations", []):
                    print(f"  - {r}")
            else:
                print(f"分析失败: {analysis}")
        else:
            print(f"LLM 分析失败: {resp.status_code} - {resp.text}")
            
    else:
        print(f"创建失败: {resp.status_code} - {resp.text}")

if __name__ == "__main__":
    test_api()
