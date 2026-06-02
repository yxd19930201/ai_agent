# UI自动化执行器

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from typing import Dict, List, Any, Optional
import time
import json
import os
import base64

class UIAutomationExecutor:
    """UI自动化执行器"""

    def __init__(self):
        self.driver = None
        self.wait_time = 10  # 默认等待时间

    def initialize_driver(self, headless=False):
        """初始化浏览器驱动"""
        options = Options()

        if headless:
            options.add_argument('--headless=new')

        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1280,800')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        self.driver = webdriver.Chrome(options=options)
        self.driver.set_page_load_timeout(30)

        # 执行脚本隐藏webdriver特征
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

    def execute_automation_steps(self, steps: List[Dict[str, Any]], base_url: str = None):
        """执行UI自动化步骤"""
        if not self.driver:
            self.initialize_driver(headless=False)  # 通常UI测试需要看到浏览器

        if base_url:
            self.driver.get(base_url)

        results = []
        for step in steps:
            try:
                result = self._execute_single_step(step)
                results.append({
                    'step': step,
                    'success': True,
                    'message': 'Step executed successfully',
                    'result': result
                })
            except Exception as e:
                results.append({
                    'step': step,
                    'success': False,
                    'message': str(e),
                    'result': None
                })
                print(f"步骤执行失败: {e}")

                # 如果某个步骤失败，可以选择继续或停止
                # 这里我们选择继续执行后续步骤
                continue

        return results

    def _execute_single_step(self, step: Dict[str, Any]):
        """执行单个步骤"""
        action_type = step.get('action_type', 'click').lower()
        element_locator = step.get('element_locator', '')
        action_params = step.get('action_params', {})

        # Handle navigate action directly (no element needed)
        if action_type == 'navigate':
            url = action_params.get('url') or element_locator
            if url:
                self.driver.get(url)
                time.sleep(2)
            return "Navigation performed"

        # Handle verify action (read-only assertion, no interaction)
        if action_type == 'verify':
            return "Verify step — observation captured by observe_after_action"

        # Handle wait action directly (no element needed)
        if action_type == 'wait':
            return self._perform_wait(action_params)

        # 等待元素出现
        element = self._find_element(element_locator)

        if action_type == 'click':
            return self._perform_click(element, action_params)
        elif action_type == 'input':
            return self._perform_input(element, action_params)
        elif action_type == 'select':
            return self._perform_select(element, action_params)
        elif action_type == 'scroll':
            return self._perform_scroll(element, action_params)
        else:
            raise ValueError(f"不支持的动作类型: {action_type}")

    def _find_element(self, locator: str):
        """查找元素"""
        wait = WebDriverWait(self.driver, self.wait_time)

        # Determine the most likely strategy based on locator syntax
        if locator.startswith('//') or locator.startswith('(//'):
            # Explicit XPath
            strategies = [(By.XPATH, locator)]
        elif locator.startswith('#') or locator.startswith('.') or '[' in locator or locator in ('body', 'html', 'input', 'button', 'a', 'form'):
            # CSS selector syntax
            strategies = [
                (By.CSS_SELECTOR, locator),
                (By.XPATH, f"//*[@id='{locator.lstrip('#')}']") if locator.startswith('#') else (By.XPATH, locator),
            ]
        else:
            # Try all strategies
            strategies = [
                (By.CSS_SELECTOR, locator),
                (By.XPATH, locator),
                (By.ID, locator.replace('id=', '')),
                (By.NAME, locator.replace('name=', '')),
                (By.CLASS_NAME, locator.replace('class=', '').split()[0] if locator.replace('class=', '') else locator),
            ]

        for by, value in strategies:
            try:
                element = wait.until(EC.presence_of_element_located((by, value)))
                return element
            except (TimeoutException, Exception):
                continue

        # Fuzzy text match fallback
        try:
            import re
            text_match = re.search(r'contains\(text\(\),\s*"([^"]+)"|contains\(@value,\s*"([^"]+)"', locator)
            if text_match:
                text_value = text_match.group(1) or text_match.group(2)
                if text_value:
                    xpath = f"//*[contains(text(), '{text_value}')]"
                    element = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
                    return element
        except Exception:
            pass

        raise NoSuchElementException(f"无法找到元素: {locator}")

    def _perform_click(self, element, params: Dict[str, Any]):
        """执行点击操作"""
        # Some SPA widgets (custom selects, icon buttons) are present but Selenium's
        # clickable condition can be overly strict. Try the normal path first, then
        # fall back to a JS click on the same located element.
        wait = WebDriverWait(self.driver, self.wait_time)
        try:
            wait.until(EC.element_to_be_clickable(element))
        except Exception:
            pass

        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        time.sleep(0.5)

        try:
            element.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", element)

        time.sleep(params.get('delay_after', 1))  # 点击后等待
        return "Click performed successfully"

    def _perform_input(self, element, params: Dict[str, Any]):
        """执行输入操作"""
        text = params.get('text', '')
        clear_first = params.get('clear', True)

        if clear_first:
            element.clear()

        element.send_keys(text)
        time.sleep(params.get('delay_after', 1))
        return f"Input '{text}' performed successfully"

    def _perform_select(self, element, params: Dict[str, Any]):
        """执行选择操作"""
        from selenium.webdriver.support.ui import Select

        select_element = Select(element)
        value = params.get('value')
        text = params.get('text')

        if value:
            select_element.select_by_value(value)
        elif text:
            select_element.select_by_visible_text(text)
        else:
            raise ValueError("选择操作需要提供'value'或'text'参数")

        time.sleep(params.get('delay_after', 1))
        return "Selection performed successfully"

    def _perform_scroll(self, element, params: Dict[str, Any]):
        """执行滚动操作"""
        behavior = params.get('behavior', 'smooth')
        block = params.get('block', 'center')

        # 滚动到元素
        self.driver.execute_script(
            "arguments[0].scrollIntoView({behavior: arguments[1], block: arguments[2]});",
            element,
            behavior,
            block
        )

        time.sleep(params.get('delay_after', 1))
        return "Scroll performed successfully"

    def _perform_wait(self, params: Dict[str, Any]):
        """执行等待操作"""
        wait_time = params.get('seconds', 1)
        time.sleep(wait_time)
        return f"Waited for {wait_time} seconds"

    def close_driver(self):
        """关闭浏览器驱动"""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def take_screenshot(self, filename: str):
        """截取屏幕截图"""
        if self.driver:
            self.driver.save_screenshot(filename)
            return True
        return False

    def take_screenshot_b64(self) -> Optional[str]:
        """Return a base64-encoded PNG screenshot, or None if no driver."""
        if self.driver:
            return self.driver.get_screenshot_as_base64()
        return None

    def observe_after_action(self, step: dict) -> "Observation":
        """Capture full page state after executing a step."""
        from agent_judge import Observation
        obs = Observation()
        if not self.driver:
            return obs
        try:
            # Wait briefly for SPA re-renders to settle
            time.sleep(1)
            obs.page_url = self.driver.current_url
            obs.page_title = self.driver.title
            obs.screenshot_b64 = self.driver.get_screenshot_as_base64()
            # Collect browser console errors
            try:
                logs = self.driver.get_log("browser")
                obs.console_errors = [
                    e["message"] for e in logs if e.get("level") in ("SEVERE", "WARNING")
                ]
            except Exception:
                obs.console_errors = []
            # Grab DOM text: prefer innerText of body (captures SPA-rendered content)
            try:
                dom_text = self.driver.execute_script(
                    "return document.body ? document.body.innerText : '';"
                ) or ""
                if len(dom_text.strip()) < 20:
                    # Fallback: collect unique visible text from key elements
                    dom_text = self.driver.execute_script(
                        "var seen=new Set();"
                        "return Array.from(document.querySelectorAll('input,button,a,label,h1,h2,h3,p'))"
                        ".map(e=>(e.innerText||e.value||e.placeholder||'').trim())"
                        ".filter(t=>t&&!seen.has(t)&&seen.add(t))"
                        ".slice(0,30).join(' | ');"
                    ) or ""
                obs.dom_snippet = dom_text[:3000]
            except Exception:
                obs.dom_snippet = ""
        except Exception as e:
            obs.error_message = str(e)
        return obs

    def validate_assertion(self, assertion: str) -> bool:
        """Check a natural-language assertion against the current page state.

        Uses simple keyword matching; for richer validation the caller can
        pass the observation to the Judge instead.
        """
        if not self.driver:
            return False
        try:
            page_text = self.driver.find_element(By.TAG_NAME, "body").text.lower()
            # Strip common assertion prefixes
            keyword = assertion.lower()
            for prefix in ("当前页面应显示", "页面应包含", "应看到", "should see", "should contain"):
                keyword = keyword.replace(prefix, "").strip()
            keyword = keyword.strip("'\"")
            return keyword in page_text
        except Exception:
            return False

    def recover_from_failure(self, action: dict, error: str) -> dict:
        """Return a recovery step suggestion based on the error type."""
        error_lower = error.lower()
        if "no such element" in error_lower or "unable to locate" in error_lower:
            return {
                "action_type": "wait",
                "action_params": {"seconds": 2},
                "description": "等待页面加载后重试",
            }
        if "element not interactable" in error_lower:
            return {
                "action_type": "scroll",
                "element_locator": action.get("element_locator", "body"),
                "action_params": {"behavior": "smooth", "block": "center"},
                "description": "滚动到元素后重试",
            }
        if "timeout" in error_lower:
            return {
                "action_type": "wait",
                "action_params": {"seconds": 3},
                "description": "等待超时后重试",
            }
        return {
            "action_type": "wait",
            "action_params": {"seconds": 1},
            "description": "通用恢复等待",
        }

# 使用示例
def example_usage():
    """使用示例"""
    executor = UIAutomationExecutor()

    # 示例步骤（通常由UI Vision Agent生成）
    steps = [
        {
            'action_type': 'click',
            'element_locator': '//button[contains(text(), "Login")]',
            'element_type': 'button',
            'action_params': {'delay_after': 2},
            'description': '点击登录按钮'
        },
        {
            'action_type': 'input',
            'element_locator': '//input[@id="username"]',
            'element_type': 'input',
            'action_params': {'text': 'test@example.com', 'clear': True},
            'description': '输入用户名'
        }
    ]

    try:
        # 执行自动化步骤
        results = executor.execute_automation_steps(steps, 'https://example.com')

        # 输出结果
        for i, result in enumerate(results):
            status = "✓" if result['success'] else "✗"
            print(f"{status} Step {i+1}: {result['step']['description']}")
            if not result['success']:
                print(f"  Error: {result['message']}")

    except Exception as e:
        print(f"执行过程中出现错误: {e}")

    finally:
        executor.close_driver()

if __name__ == "__main__":
    example_usage()