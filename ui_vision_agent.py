# 视觉智能UI自动化测试生成器

import openai
try:
    from openai import OpenAI
except ImportError:
    from openai import OpenAI
import cv2
import numpy as np
from PIL import Image
import pytesseract
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import io
import base64
from typing import Dict, List, Tuple, Any, Optional
import json
import time
from dataclasses import dataclass
import os
from config import Config

@dataclass
class ElementInfo:
    """页面元素信息"""
    tag: str
    id: str
    class_name: str
    text: str
    xpath: str
    css_selector: str
    position: Tuple[int, int, int, int]  # x, y, width, height
    accessibility_label: str

@dataclass
class ActionStep:
    """UI操作步骤"""
    action_type: str  # 'click', 'input', 'select', 'scroll', 'wait'
    element_locator: str
    element_type: str
    action_params: Dict[str, Any]
    description: str

class VisualElementDetector:
    """视觉元素检测器"""

    def __init__(self):
        self.element_templates = {}

    def detect_elements_from_screenshot(self, screenshot_path: str) -> List[ElementInfo]:
        """从截图中检测UI元素"""
        # 读取图像
        img = cv2.imread(screenshot_path)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # 使用OCR识别文本元素
        ocr_data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)

        elements = []

        # 遍历OCR结果
        for i in range(len(ocr_data['text'])):
            if int(ocr_data['conf'][i]) > 30:  # 置信度阈值
                x = ocr_data['left'][i]
                y = ocr_data['top'][i]
                w = ocr_data['width'][i]
                h = ocr_data['height'][i]
                text = ocr_data['text'][i].strip()

                if text:
                    element = ElementInfo(
                        tag='text_element',
                        id=f'ocr_text_{i}',
                        class_name='ocr_text',
                        text=text,
                        xpath=f'//*[contains(text(), "{text}") or contains(@value, "{text}")]',
                        css_selector=f'*:contains("{text}")',
                        position=(x, y, w, h),
                        accessibility_label=text
                    )
                    elements.append(element)

        # 还可以添加计算机视觉算法来检测按钮、输入框等
        elements.extend(self._detect_visual_elements(img))

        return elements

    def _detect_visual_elements(self, img) -> List[ElementInfo]:
        """使用计算机视觉技术检测按钮、输入框等"""
        elements = []

        # 检测矩形区域（可能是按钮或输入框）
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)

        # 查找轮廓
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for i, contour in enumerate(contours):
            x, y, w, h = cv2.boundingRect(contour)

            # 过滤掉太小的区域
            if w > 20 and h > 10:
                # 根据尺寸和形状判断元素类型
                aspect_ratio = w / h
                area = cv2.contourArea(contour)

                element_type = 'button' if area > 500 and 0.5 < aspect_ratio < 3 else 'other'

                element = ElementInfo(
                    tag='div',
                    id=f'visual_elem_{i}',
                    class_name=element_type,
                    text='',
                    xpath=f'//div[{i+1}]',  # 简化的XPath
                    css_selector=f'div:nth-child({i+1})',
                    position=(x, y, w, h),
                    accessibility_label=f'{element_type} at ({x}, {y})'
                )
                elements.append(element)

        return elements

class PageAnalyzer:
    """页面分析器 - 从网页URL分析DOM结构"""

    def __init__(self):
        self.driver = None

    def initialize_driver(self):
        """初始化浏览器驱动"""
        options = Options()
        options.add_argument('--headless')  # 无头模式
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        self.driver = webdriver.Chrome(options=options)

    def get_page_structure(self, url: str) -> Dict[str, Any]:
        """获取页面DOM结构和元素"""
        if not self.driver:
            self.initialize_driver()

        self.driver.get(url)
        time.sleep(2)  # 等待页面加载

        # 获取完整的页面HTML
        html = self.driver.page_source
        soup = BeautifulSoup(html, 'html.parser')

        elements = []

        # 查找所有可交互的元素
        interactable_tags = ['button', 'input', 'textarea', 'select', 'a', '[role="button"]']

        for tag_name in interactable_tags:
            for elem in soup.select(tag_name):
                # 获取元素属性
                attrs = dict(elem.attrs)

                element_info = ElementInfo(
                    tag=elem.name,
                    id=attrs.get('id', ''),
                    class_name=attrs.get('class', [''])[0] if attrs.get('class') else '',
                    text=elem.get_text(strip=True),
                    xpath=self._get_xpath(elem),
                    css_selector=self._get_css_selector(elem),
                    position=(0, 0, 0, 0),  # 页面分析无法获取位置
                    accessibility_label=attrs.get('aria-label', '')
                )
                elements.append(element_info)

        return {
            'url': url,
            'title': soup.title.string if soup.title else '',
            'elements': elements,
            'html_snapshot': html
        }

    def _get_xpath(self, element) -> str:
        """生成元素的XPath"""
        path = []
        child = element.parent.find_next_sibling() if element.parent else None
        for parent in element.parents:
            siblings = parent.find_all(element.name, recursive=False)
            if len(siblings) > 1:
                index = siblings.index(element) + 1
                path.append(f"{element.name}[{index}]")
            else:
                path.append(element.name)
            element = parent
        return "//" + "/".join(reversed(path))

    def _get_css_selector(self, element) -> str:
        """生成元素的CSS选择器"""
        selector_parts = []
        current = element

        while current and current.name != '[document]':
            part = current.name

            if current.get('id'):
                part += f"#{current.get('id')[0] if isinstance(current.get('id'), list) else current.get('id')}"
                selector_parts.insert(0, part)
                break  # ID是唯一的，停止向上追溯
            elif current.get('class'):
                classes = current.get('class')
                if isinstance(classes, list):
                    classes = '.'.join(classes)
                else:
                    classes = '.'.join(classes.split())
                part += f".{classes}"

            # 计算同类型兄弟节点数量
            siblings = current.parent.find_all(current.name, recursive=False) if current.parent else []
            if len(siblings) > 1:
                index = siblings.index(current) + 1
                part += f":nth-of-type({index})"

            selector_parts.insert(0, part)
            current = current.parent

        return ">".join(selector_parts)

class UIVisionAgent:
    """UI视觉智能体"""

    def __init__(self, api_key: str = None):
        # 验证配置
        Config.validate()

        # 根据配置选择AI提供商
        if Config.AI_PROVIDER == "deepseek":
            from openai import OpenAI
            self.client = OpenAI(
                api_key=Config.DEEPSEEK_API_KEY,
                base_url=Config.DEEPSEEK_BASE_URL
            )
            self.model_name = Config.DEEPSEEK_MODEL_NAME
        else:  # 默认使用OpenAI
            from openai import OpenAI
            self.client = OpenAI(api_key=Config.OPENAI_API_KEY or api_key)
            self.model_name = Config.MODEL_NAME

        self.visual_detector = VisualElementDetector()
        self.page_analyzer = PageAnalyzer()

    def generate_ui_automation_from_screenshot(self,
                                             screenshot_path: str,
                                             frontend_url: str,
                                             target_action: str = None) -> List[ActionStep]:
        """根据截图和前端链接生成UI自动化流程"""

        # 1. 从截图中检测视觉元素
        print("正在分析截图中的UI元素...")
        screenshot_elements = self.visual_detector.detect_elements_from_screenshot(screenshot_path)

        # 2. 从页面URL分析DOM结构
        print("正在分析页面DOM结构...")
        page_data = self.page_analyzer.get_page_structure(frontend_url)
        dom_elements = page_data['elements']

        # 3. 结合视觉和DOM信息生成自动化流程
        automation_steps = self._generate_automation_steps(
            screenshot_elements,
            dom_elements,
            target_action,
            page_data
        )

        return automation_steps

    def _generate_automation_steps(self,
                                 screenshot_elements: List[ElementInfo],
                                 dom_elements: List[ElementInfo],
                                 target_action: str,
                                 page_data: Dict[str, Any]) -> List[ActionStep]:
        """生成UI自动化步骤"""

        # 使用AI分析截图和页面数据，生成测试步骤
        prompt = f"""
        基于以下页面信息，生成UI自动化测试步骤：

        页面标题: {page_data['title']}

        从截图中识别到的元素:
        {json.dumps([{
            'text': e.text,
            'position': e.position,
            'accessibility_label': e.accessibility_label
        } for e in screenshot_elements[:10]], indent=2, ensure_ascii=False)}

        从页面DOM中识别到的元素:
        {json.dumps([{
            'tag': e.tag,
            'id': e.id,
            'class_name': e.class_name,
            'text': e.text,
            'xpath': e.xpath,
            'css_selector': e.css_selector
        } for e in dom_elements[:10]], indent=2, ensure_ascii=False)}

        目标操作: {target_action or '用户希望在页面上执行的操作'}

        请生成一系列UI自动化步骤，每个步骤应包含:
        1. 动作类型 (click, input, select, scroll等)
        2. 元素定位器 (最可靠的定位方式)
        3. 元素类型
        4. 动作参数
        5. 步骤描述

        返回JSON格式的步骤列表。
        """

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.3
        )

        # 解析AI生成的结果
        response_text = response.choices[0].message.content

        # 提取JSON部分
        import re
        json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
        if json_match:
            try:
                steps_data = json.loads(json_match.group(0))
                steps = []
                for step_data in steps_data:
                    step = ActionStep(
                        action_type=step_data.get('action_type', 'click'),
                        element_locator=step_data.get('element_locator', ''),
                        element_type=step_data.get('element_type', 'button'),
                        action_params=step_data.get('action_params', {}),
                        description=step_data.get('description', '')
                    )
                    steps.append(step)
                return steps
            except json.JSONDecodeError:
                print("无法解析AI响应中的JSON数据")
                return self._fallback_steps(screenshot_elements, dom_elements, target_action)
        else:
            print("AI响应中没有找到JSON格式的数据")
            return self._fallback_steps(screenshot_elements, dom_elements, target_action)

    def _fallback_steps(self,
                       screenshot_elements: List[ElementInfo],
                       dom_elements: List[ElementInfo],
                       target_action: str) -> List[ActionStep]:
        """备选方案：基于检测到的元素生成基本步骤"""
        steps = []

        # 寻找与目标操作相关的元素
        if target_action:
            target_keywords = target_action.lower().split()

            # 在截图元素中查找匹配的元素
            for element in screenshot_elements:
                if any(keyword in element.text.lower() for keyword in target_keywords):
                    steps.append(ActionStep(
                        action_type='click',
                        element_locator=element.xpath,
                        element_type=element.tag,
                        action_params={},
                        description=f'点击文本包含"{element.text}"的元素以执行"{target_action}"操作'
                    ))
                    break

        # 如果没有找到匹配元素，使用DOM元素
        if not steps and dom_elements:
            # 默认点击第一个按钮或链接
            clickable_elements = [e for e in dom_elements if e.tag in ['button', 'a']]
            if clickable_elements:
                element = clickable_elements[0]
                steps.append(ActionStep(
                    action_type='click',
                    element_locator=element.xpath,
                    element_type=element.tag,
                    action_params={},
                    description=f'点击页面上的{element.tag}元素'
                ))

        return steps

# 使用示例
def example_usage():
    """使用示例"""
    # agent = UIVisionAgent(api_key="your-api-key")

    # screenshot_path = "path/to/screenshot.png"
    # frontend_url = "https://example.com"
    # target_action = "登录到我的账户"

    # automation_steps = agent.generate_ui_automation_from_screenshot(
    #     screenshot_path=screenshot_path,
    #     frontend_url=frontend_url,
    #     target_action=target_action
    # )

    # for step in automation_steps:
    #     print(f"步骤: {step.description}")
    #     print(f"操作: {step.action_type}")
    #     print(f"定位器: {step.element_locator}")
    #     print("---")

if __name__ == "__main__":
    example_usage()