#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
API测试生成器 - 演示脚本

此脚本演示如何使用API测试生成器功能，
基于API文档自动生成自动化测试代码。
"""

import os
import sys
import json
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from api_test_generator import SmartApiTestAgent
from config import Config


def demo_api_test_generation():
    """演示API测试生成功能"""
    print("\n" + "="*60)
    print("演示: API测试代码生成功能")
    print("="*60)

    # 示例OpenAPI文档
    sample_openapi_doc = {
        "openapi": "3.0.0",
        "info": {
            "title": "用户管理系统API",
            "version": "1.0.0",
            "description": "管理用户信息的REST API"
        },
        "servers": [
            {"url": "https://api.example.com/v1"}
        ],
        "paths": {
            "/users": {
                "post": {
                    "summary": "创建用户",
                    "description": "创建一个新的用户",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {
                                            "type": "string",
                                            "example": "张三",
                                            "description": "用户姓名"
                                        },
                                        "email": {
                                            "type": "string",
                                            "format": "email",
                                            "example": "zhangsan@example.com",
                                            "description": "用户邮箱"
                                        },
                                        "age": {
                                            "type": "integer",
                                            "example": 25,
                                            "minimum": 0,
                                            "maximum": 150,
                                            "description": "用户年龄"
                                        }
                                    },
                                    "required": ["name", "email"]
                                }
                            }
                        }
                    },
                    "responses": {
                        "201": {
                            "description": "用户创建成功",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {
                                                "type": "integer",
                                                "example": 1
                                            },
                                            "name": {
                                                "type": "string",
                                                "example": "张三"
                                            },
                                            "email": {
                                                "type": "string",
                                                "format": "email",
                                                "example": "zhangsan@example.com"
                                            },
                                            "created_at": {
                                                "type": "string",
                                                "format": "date-time",
                                                "example": "2023-01-01T00:00:00Z"
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "400": {
                            "description": "请求参数错误",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "error": {
                                                "type": "string",
                                                "example": "Invalid input"
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "/users/{id}": {
                "get": {
                    "summary": "获取用户信息",
                    "description": "根据ID获取用户详细信息",
                    "parameters": [
                        {
                            "name": "id",
                            "in": "path",
                            "required": True,
                            "schema": {
                                "type": "integer"
                            },
                            "description": "用户ID"
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "用户信息",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {
                                                "type": "integer",
                                                "example": 1
                                            },
                                            "name": {
                                                "type": "string",
                                                "example": "张三"
                                            },
                                            "email": {
                                                "type": "string",
                                                "format": "email",
                                                "example": "zhangsan@example.com"
                                            },
                                            "age": {
                                                "type": "integer",
                                                "example": 25
                                            }
                                        }
                                    }
                                }
                            }
                        },
                        "404": {
                            "description": "用户不存在"
                        }
                    }
                },
                "put": {
                    "summary": "更新用户信息",
                    "description": "根据ID更新用户信息",
                    "parameters": [
                        {
                            "name": "id",
                            "in": "path",
                            "required": True,
                            "schema": {
                                "type": "integer"
                            },
                            "description": "用户ID"
                        }
                    ],
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {
                                            "type": "string",
                                            "example": "李四"
                                        },
                                        "email": {
                                            "type": "string",
                                            "format": "email",
                                            "example": "lisi@example.com"
                                        },
                                        "age": {
                                            "type": "integer",
                                            "example": 30
                                        }
                                    }
                                }
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "用户信息更新成功"
                        },
                        "404": {
                            "description": "用户不存在"
                        }
                    }
                },
                "delete": {
                    "summary": "删除用户",
                    "description": "根据ID删除用户",
                    "parameters": [
                        {
                            "name": "id",
                            "in": "path",
                            "required": True,
                            "schema": {
                                "type": "integer"
                            },
                            "description": "用户ID"
                        }
                    ],
                    "responses": {
                        "204": {
                            "description": "用户删除成功"
                        },
                        "404": {
                            "description": "用户不存在"
                        }
                    }
                }
            }
        }
    }

    print("📚 示例API文档已准备就绪")
    print(f"   包含 {len(sample_openapi_doc['paths'])} 个主要路径")

    # 统计API端点数量
    endpoint_count = 0
    for path, methods in sample_openapi_doc['paths'].items():
        endpoint_count += len(methods)
    print(f"   总共 {endpoint_count} 个API端点")

    try:
        print("\n🔧 正在初始化API测试生成器...")

        # 检查API密钥配置
        if not Config.OPENAI_API_KEY or Config.OPENAI_API_KEY == "your_openai_api_key_here":
            print("⚠️  警告: 未配置OpenAI API密钥")
            print("   演示将使用模拟数据")

            # 模拟生成结果
            print("\n🔄 模拟API测试代码生成...")
            print("✅ 生成了完整的API测试套件")
            print("✅ 包含创建、获取、更新、删除用户的测试用例")
            print("✅ 包含成功和错误场景的测试用例")

            # 显示示例测试代码结构
            print("\n📋 生成的测试代码结构:")
            print("   class TestPostUsers:")
            print("     - test_post_users_success()          # 创建用户成功")
            print("     - test_post_users_validation_errors() # 创建用户验证错误")
            print("   class TestGetUsersById:")
            print("     - test_get_users_by_id_success()      # 获取用户成功")
            print("     - test_get_users_by_id_not_found()    # 用户不存在")
            print("   class TestPutUsersById:")
            print("     - test_put_users_by_id_success()      # 更新用户成功")
            print("     - test_put_users_by_id_not_found()    # 用户不存在")
            print("   class TestDeleteUsersById:")
            print("     - test_delete_users_by_id_success()   # 删除用户成功")
            print("     - test_delete_users_by_id_not_found() # 用户不存在")

        else:
            print("   API密钥已配置，可以生成真实测试代码")

            # 实际初始化智能API测试代理
            agent = SmartApiTestAgent(Config.OPENAI_API_KEY)

            print("\n🔄 正在生成API测试代码...")

            # 生成API测试
            result = agent.generate_api_tests(
                api_doc=sample_openapi_doc,
                doc_format='json',
                base_url='https://api.example.com/v1'
            )

            if result.get('error'):
                print(f"❌ 生成测试时出错: {result['error']}")
            else:
                print(f"✅ 成功生成API测试代码!")
                print(f"✅ 解析了 {result['summary']['total_endpoints']} 个API端点")

                # 显示一些生成的测试代码片段
                if result['test_code']:
                    print("\n📝 生成的测试代码示例:")
                    # 只显示代码的前几行作为示例
                    lines = result['test_code'].split('\n')
                    for i, line in enumerate(lines[:15]):  # 显示前15行
                        print(f"   {line}")
                    if len(lines) > 15:
                        print(f"   ... (还有 {len(lines) - 15} 行)")

    except Exception as e:
        print(f"❌ 演示过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


def demo_different_api_formats():
    """演示不同API文档格式的支持"""
    print("\n" + "-"*50)
    print("支持的API文档格式:")
    print("-"*50)

    formats = [
        ("OpenAPI 3.0", "JSON/YAML格式的OpenAPI规范"),
        ("Swagger 2.0", "Swagger规范格式"),
        ("JSON Schema", "符合API规范的JSON格式"),
        ("YAML", "YAML格式的API文档")
    ]

    for fmt, desc in formats:
        print(f"• {fmt:<15s} - {desc}")

    print("\n🔍 智能解析功能:")
    print("  • 自动检测文档格式")
    print("  • 解析API端点、参数和响应")
    print("  • 生成相应的测试用例")
    print("  • 支持复杂的嵌套数据结构")


def demo_integration_with_smart_agent():
    """演示与智能测试代理的集成"""
    print("\n" + "-"*50)
    print("与智能测试代理集成:")
    print("-"*50)

    print("📋 现在可以通过SmartUITestAgent同时使用所有功能:")
    print("   from smart_ui_test_agent import SmartUITestAgent")
    print("   agent = SmartUITestAgent(api_key='your-key')")
    print("")
    print("   # 生成API测试")
    print("   api_result = agent.generate_api_tests_from_documentation(")
    print("       api_doc=documentation,")
    print("       doc_format='openapi',")
    print("       base_url='https://api.example.com'")
    print("   )")
    print("")
    print("   # 生成UI测试")
    print("   ui_result = agent.analyze_frontend_and_generate_automation(")
    print("       screenshot_path='screen.png',")
    print("       frontend_url='https://example.com',")
    print("       target_action='用户登录'")
    print("   )")


def main():
    """主函数"""
    print("🚀 API测试代码生成器 - 功能演示")
    print("=========================================")

    print("📋 功能简介:")
    print("  • 解析OpenAPI/Swagger文档")
    print("  • 自动识别API端点和参数")
    print("  • 生成完整的API测试套件")
    print("  • 包含成功和错误场景测试")
    print("  • 验证响应结构和状态码")

    # 运行演示
    demo_api_test_generation()
    demo_different_api_formats()
    demo_integration_with_smart_agent()

    print("\n" + "="*60)
    print("使用指南")
    print("="*60)
    print("1. 准备API文档 (JSON或YAML格式)")
    print("2. 配置OpenAI API密钥")
    print("3. 调用generate_api_tests_from_documentation方法")
    print("4. 获取生成的测试代码")
    print("\n💡 提示: API测试生成器会自动生成包括边界值测试、")
    print("   错误处理测试在内的完整测试套件。")


if __name__ == "__main__":
    main()