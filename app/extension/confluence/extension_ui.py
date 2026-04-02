from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait

from selenium_ui.base_page import BasePage
from selenium_ui.confluence.pages.selectors import EditorLocators, PageLocators
from selenium_ui.conftest import print_timing
from util.conf import CONFLUENCE_SETTINGS
from selenium.webdriver.support import expected_conditions as ec

TIMEOUT = 20
CIPE_EDIT_BUTTON_SELECTOR = "h2[id*='-Loremipsum1'] span.cipe-edit-link-placeholder"
CIPE_IFRAME = (By.ID, "cipe-frame")

def app_specific_action_edit_page_via_cipe(webdriver, datasets):
    page = BasePage(webdriver)
    if datasets['custom_pages']:
        app_specific_page_id = datasets['custom_page_id']

    @print_timing("selenium_app_custom_action")
    def measure():
        @print_timing("selenium_app_custom_action:view_page")
        def measure_view_page():
            page.go_to_url(f"{CONFLUENCE_SETTINGS.server_url}/pages/viewpage.action?pageId={app_specific_page_id}")
            page.wait_until_visible(PageLocators.page_title)  # Wait for title field visible
            page.wait_until_visible((By.CSS_SELECTOR, CIPE_EDIT_BUTTON_SELECTOR))

        measure_view_page()

        @print_timing("selenium_app_custom_action:edit_page_with_CIPE")
        def measure_edit_page_with_cipe():
            page.get_element((By.CSS_SELECTOR, CIPE_EDIT_BUTTON_SELECTOR)).click()
            page.wait_until_visible(CIPE_IFRAME)
            cipe_frame = page.get_element(CIPE_IFRAME)
            wait_editor_cipe_ready(driver=webdriver, el=cipe_frame)
            webdriver.switch_to.frame(cipe_frame)
            page.wait_until_visible(EditorLocators.publish_button)
            page.wait_until_invisible((By.XPATH, "//*[@id='tinymce']/p[text()='wysiwygContent']"))

        measure_edit_page_with_cipe()

        try:
            write_content(driver=webdriver, page=page)
        except Exception as e:
            print(e)

        @print_timing("selenium_app_custom_action:edit_page_save_and_close_CIPE")
        def measure_edit_page_save_and_close_cipe():
            page.get_element(EditorLocators.publish_button).click()
            webdriver.switch_to.default_content()
            page.wait_until_invisible(CIPE_IFRAME)
            wait_until_present(driver=webdriver, selector_name=PageLocators.page_title)

        measure_edit_page_save_and_close_cipe()

    measure()


def write_content(driver, page):
    wait_until_available_to_switch(driver, EditorLocators.page_content_field)
    wait_until_present(driver=driver, selector_name=(By.TAG_NAME, "H2"))
    wait_until_invisible(driver=driver, selector_name=(By.XPATH, "//*[@id='tinymce']/p[text()='wysiwygContent']"))
    text = BasePage.generate_random_string(30)
    page.execute_js(f"tinymce=document.getElementById('tinymce'); "
                    f"tag_p = document.createElement('p'); "
                    f"tag_p.textContent += '{text}'; "
                    f"tinymce.appendChild(tag_p)")
    driver.switch_to.parent_frame()


def wait_until_available_to_switch(driver, selector_name):
    selector = get_selector(get_app_version(driver), selector_name)
    return WebDriverWait(driver, TIMEOUT).until(ec.frame_to_be_available_and_switch_to_it(selector))


def wait_until_cipe_ready(driver, selector_name):
    selector = get_selector(get_app_version(driver), selector_name)
    return WebDriverWait(driver, TIMEOUT).until(ec.frame_to_be_available_and_switch_to_it(selector))


def get_app_version(driver):
    return driver.app_version if 'app_version' in dir(driver) else None


def get_selector(app_version, selector_name):
    selector = selector_name.get(app_version) if type(selector_name) == dict else selector_name
    if selector is None:
        raise Exception(f'Selector {selector_name} for version {app_version} is not found')
    return selector


def wait_until_present(driver, selector_name):
    selector = get_selector(get_app_version(driver), selector_name)
    return WebDriverWait(driver, TIMEOUT).until(ec.presence_of_element_located(selector))


def wait_until_invisible(driver, selector_name):
    selector = get_selector(get_app_version(driver), selector_name)
    return WebDriverWait(driver, TIMEOUT).until(ec.invisibility_of_element(selector))


def wait_editor_cipe_ready(driver, el):
    wait = WebDriverWait(driver, TIMEOUT)
    wait.until(ElementHasCSSClass(el, "cipe-ready"))


class ElementHasCSSClass(object):
    def __init__(self, element, css_class):
        self.element = element
        self.css_class = css_class

    def __call__(self, driver):
        return self.css_class in self.element.get_attribute("class")
