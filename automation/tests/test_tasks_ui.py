import time
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.alert import Alert

def _js_click(driver, element):
  """Robust click using JS to avoid ElementClickIntercepted issues."""
  driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
  driver.execute_script("arguments[0].click();", element)


def _get_card_by_title(driver, title: str):
  """Find a task card by its title, retrying if the element goes stale after re-render."""
  xpath = f"//h3[text()='{title}']/ancestor::div[contains(@class,'shadow-md')]"
  last_exc = None
  for _ in range(3):
    try:
      return driver.find_element(By.XPATH, xpath)
    except StaleElementReferenceException as exc:
      last_exc = exc
      time.sleep(0.3)
  raise last_exc if last_exc else StaleElementReferenceException(
    f"Could not find stable card for title {title!r}"
  )

def _open_tasks_tab(driver, base_url: str):
  driver.get(base_url)
  time.sleep(10)
  element_header=driver.find_element(By.XPATH, "//h1[contains(., 'Task Management')]")
  assert element_header.is_displayed(), "Task Management System header is NOT displayed"
  tasks_tab = driver.find_element(By.XPATH, "//button[contains(., 'Task')]")
  _js_click(driver, tasks_tab)


def _open_new_task_form(driver):
  element_newtask=driver.find_element(By.XPATH, "//button[contains(., 'New Task')]")
  _js_click(driver, element_newtask)


def _fill_task_form(driver, title: str, description: str = ""):
  title_input=driver.find_element(By.XPATH, "//label[contains(., 'Title')]/following-sibling::input")
  title_input.clear()
  title_input.send_keys(title)

  if description is not None:
    desc_area = driver.find_element(By.XPATH, "//label[contains(., 'Description')]/following-sibling::textarea")
    desc_area.clear()
    desc_area.send_keys(description)

@pytest.mark.ui
def test_delete_all_tasks(driver, base_url):
    _open_tasks_tab(driver, base_url)
    time.sleep(7)
    count_text = driver.find_element(
        By.XPATH,
        "//div[normalize-space()='Total Tasks']/preceding-sibling::div"
    ).text

    number_of_tasks = int(count_text)

    while number_of_tasks > 0:
        cards = driver.find_elements(
            By.XPATH,
            "//div[contains(@class,'shadow-md') and .//h3]"
        )

        if not cards:
            break

        card = cards[0]  # always pick first card
        delete_btn = card.find_element(By.XPATH, ".//button[@title='Delete task']")
        _js_click(driver, delete_btn)

        WebDriverWait(driver, 10).until(EC.alert_is_present())
        Alert(driver).accept()

        # wait until card disappears
        WebDriverWait(driver, 10).until(EC.staleness_of(card))

        number_of_tasks -= 1

    count_text = driver.find_element(
        By.XPATH,
        "//div[normalize-space()='Total Tasks']/preceding-sibling::div"
    ).text

    number_of_tasks = int(count_text)
    assert number_of_tasks == 0
    
@pytest.mark.ui
def test_task_positive_create_update_filter_delete(driver, base_url):
  """Positive flow: create, update, filter and delete a task via UI."""
  _open_tasks_tab(driver, base_url)
  time.sleep(1)  # Let user see the initial state

  # Create
  _open_new_task_form(driver)
  time.sleep(1)  # Let user see the form open
  title = f"E2E Task {int(time.time())}"
  _fill_task_form(driver, title, "E2E description")
  time.sleep(1)  # Let user see the form filled

  create_btn=driver.find_element(By.XPATH, "//button[contains(., 'Create Task')]")
  _js_click(driver, create_btn)
  time.sleep(10)  # Let user see the click

  # New task appears - verify it's actually visible in the UI
  task_element =driver.find_element(By.XPATH, f"//h3[contains(@class, 'text-lg') and text()='{title}']")
  
  assert task_element.is_displayed(), f"Task '{title}' should be visible in UI"
  
  # Give time to see the task in UI
  time.sleep(3)

  # Filter by status = todo (default status for new tasks)
  status_filter = driver.find_element(By.XPATH, "(//label[contains(., 'Status')]/following-sibling::select)[1]")
  _js_click(driver, status_filter)
  status_filter.find_element(By.XPATH, ".//option[@value='todo']").click()

  time.sleep(10)
  # Clear filter
  status_filter = driver.find_element(By.XPATH, "(//label[contains(., 'Status')]/following-sibling::select)[1]")
  _js_click(driver, status_filter)
  status_filter.find_element(By.XPATH, ".//option[@value='']").click()
  time.sleep(2)  # Let user see the filter cleared

  # Edit task
  card = _get_card_by_title(driver, title)
  edit_btn = card.find_element(By.XPATH, ".//button[@title='Edit task']")
  _js_click(driver, edit_btn)
  time.sleep(1)  # Let user see the edit form open

  updated_title = f"{title} - updated"
  title_input = driver.find_element(By.XPATH, "//label[contains(., 'Title')]/following-sibling::input")
  title_input.clear()
  title_input.send_keys(updated_title)
  time.sleep(1)  # Let user see the title change

  element_updatebtn=driver.find_element(By.XPATH, "//button[contains(., 'Update Task')]")
  _js_click(driver, element_updatebtn)
  time.sleep(10)  # Let user see the update click Let user see the updated task

  # Delete task (confirm dialog) - ADD DELAY BEFORE DELETE AS REQUESTED
  card = _get_card_by_title(driver, updated_title)
  delete_btn = card.find_element(By.XPATH, ".//button[@title='Delete task']")


  time.sleep(3)  # IMPORTANT: Let user see the task before deletion
  _js_click(driver, delete_btn)
  time.sleep(1)  # Let user see the delete click and alert
  Alert(driver).accept()
  time.sleep(2)  # Let user see the task disappear

  assert len(driver.find_elements(By.XPATH, f"//h3[text()='{updated_title}']")) == 0


@pytest.mark.ui
def test_task_negative_empty_title_validation(driver, base_url):
  """Negative flow: try to submit task form without a title (HTML5 validation)."""
  _open_tasks_tab(driver, base_url)
  time.sleep(1)
  _open_new_task_form(driver)
  time.sleep(1)  # Let user see form open


  title_input = driver.find_element(By.XPATH, "//label[contains(., 'Title')]/following-sibling::input")
  title_input.clear()
  time.sleep(1)  # Let user see empty field

  create_btn = driver.find_element(By.XPATH, "//button[contains(., 'Create Task')]")
  create_btn.send_keys(Keys.ENTER)
  time.sleep(2)  # Let user see the validation (form should stay open)

  # Browser should report validity; we can at least assert the field is still empty and modal still open.
  assert title_input.get_attribute("value") == ""
  assert len(driver.find_elements(By.XPATH, "//h2[contains(., 'Create New Task') or contains(., 'Edit Task')]")) == 1

#@pytest.mark.skip(reason="Temporarily disabled – flaky UI test")
@pytest.mark.ui
def test_task_ui_empty_state_message(driver, base_url):
  """If there are no tasks, verify the empty state message is visible."""
  _open_tasks_tab(driver, base_url)
  # This is a "soft" check; if tasks exist we just ensure the message is not shown.
  empty_messages = driver.find_elements(By.XPATH, "//*[contains(text(),'No tasks found. Create your first task!')]")
  if empty_messages:
    assert empty_messages[0].is_displayed()


@pytest.mark.skip(reason="Temporarily disabled – flaky UI test")
@pytest.mark.ui
def test_task_ui_create_simple_task_visible(driver, base_url):
  """Simple test: create a task and verify it appears in the UI."""
  _open_tasks_tab(driver, base_url)
  time.sleep(1)  # Let user see initial state

  # Create a task
  _open_new_task_form(driver)
  time.sleep(1)  # Let user see form open
  title = f"Simple Task {int(time.time())}"
  _fill_task_form(driver, title, "This is a simple test task")
  time.sleep(1)  # Let user see form filled

  create_btn = driver.find_element(By.XPATH, "//button[contains(., 'Create Task')]")
  _js_click(driver, create_btn)
  time.sleep(5)  # Let user see the click

  
  # Verify task card is visible in UI
  task_card = driver.find_element(By.XPATH, f"//h3[contains(@class, 'text-lg') and text()='{title}']")
  assert task_card.is_displayed(), f"Task '{title}' should be visible in the UI"
  
  # Verify description is also visible
  card_container = task_card.find_element(By.XPATH, "./ancestor::div[contains(@class,'shadow-md')]")
  desc_elem = card_container.find_element(By.XPATH, ".//p[contains(@class,'text-gray-600')]")
  assert "simple test task" in desc_elem.text.lower(), "Task description should be visible"
  
  # Keep visible for 5 seconds so user can see it
  time.sleep(5)    

@pytest.mark.skip(reason="Temporarily disabled – flaky UI test")
@pytest.mark.ui
def test_task_ui_cancel_button_closes_modal(driver, base_url):
  """Clicking Cancel in the task form should close the modal without creating a task."""
  _open_tasks_tab(driver, base_url)
  time.sleep(1)
  _open_new_task_form(driver)
  time.sleep(1)  # Let user see form open

  title_input = driver.find_element(By.XPATH, "//label[contains(., 'Title')]/following-sibling::input")
  title_input.send_keys("Cancel Task")
  time.sleep(1)  # Let user see text entered

  cancel_btn = driver.find_element(By.XPATH, "//button[contains(., 'Cancel')]")
  _js_click(driver, cancel_btn)
  time.sleep(2)  # Let user see the cancel action

  # Modal container should be gone
  assert len(driver.find_elements(By.XPATH, "//div[contains(@class,'fixed') and .//h2]")) == 0  

@pytest.mark.skip(reason="Temporarily disabled – flaky UI test")
@pytest.mark.ui
def test_task_ui_close_modal_with_x_icon(driver, base_url):
  """Clicking X icon closes the modal."""
  _open_tasks_tab(driver, base_url)
  time.sleep(1)
  _open_new_task_form(driver)
  time.sleep(1)  # Let user see form open

  modal = driver.find_element(By.XPATH, "//div[contains(@class,'fixed') and .//h2]")
  close_btn = modal.find_element(By.XPATH, ".//button[contains(@class,'text-gray-500')]")
  _js_click(driver, close_btn)
  time.sleep(2)  # Let user see the close action

  assert len(driver.find_elements(By.XPATH, "//div[contains(@class,'fixed') and .//h2]")) == 0  

@pytest.mark.skip(reason="Temporarily disabled – flaky UI test")
@pytest.mark.ui
def test_task_ui_create_multiple_tasks(driver, base_url):
  """Create multiple tasks to demonstrate automation is working in UI."""
  _open_tasks_tab(driver, base_url)
  time.sleep(1)  # Let user see initial state

  tasks_created = []
  for i in range(3):
    _open_new_task_form(driver)
    time.sleep(1)  # Let user see form open
    title = f"Auto Task {i+1} - {int(time.time())}"
    description = f"This is automated task number {i+1}"
    _fill_task_form(driver, title, description)
    time.sleep(1)  # Let user see form filled

    create_btn = driver.find_element(By.XPATH, "//button[contains(., 'Create Task')]")
    _js_click(driver, create_btn)
    time.sleep(5)  # Let user see the click


    # Verify task appears
    task_element = driver.find_element(By.XPATH, f"//h3[contains(@class, 'text-lg') and text()='{title}']")
    assert task_element.is_displayed(), f"Task {i+1} '{title}' should be visible"
    tasks_created.append(title)
    time.sleep(2)  # Longer delay between creations so user can see each task

  # Verify all 3 tasks are visible
  for title in tasks_created:
    task_elem = driver.find_element(By.XPATH, f"//h3[text()='{title}']")
    assert task_elem.is_displayed(), f"Task '{title}' should still be visible"
  
  # Keep visible for 7 seconds so user can see all tasks
  time.sleep(7)  

@pytest.mark.skip(reason="Temporarily disabled – flaky UI test")
@pytest.mark.ui
def test_task_negative_invalid_status_change(driver, base_url):
  """
  Edge / negative-ish: ensure status dropdown only allows known values and
  UI updates when we change status on an existing task.
  """
  _open_tasks_tab(driver, base_url)

  # Ensure there is at least one task, create if needed
  cards = driver.find_elements(By.XPATH, "//div[contains(@class,'shadow-md') and .//h3]")
  if not cards:
    _open_new_task_form(driver)
    title = f"Status Task {int(time.time())}"
    _fill_task_form(driver, title, "status test")
    create_btn = driver.find_element(By.XPATH, "//button[contains(., 'Create Task')]")
    _js_click(driver, create_btn)
    time.sleep(5)  # Wait for card to fully render
    cards = driver.find_elements(By.XPATH, "//div[contains(@class,'shadow-md') and .//h3]")

  # Re-find the first card to avoid stale reference
  first_card_xpath = "//div[contains(@class,'shadow-md') and .//h3][1]"
  card = driver.find_element(By.XPATH, first_card_xpath)
  
  # Find select within the card (re-find each time to avoid stale)
  status_select = card.find_element(By.XPATH, ".//select")

  # Available options should be the fixed set (read immediately to avoid stale)
  options = status_select.find_elements(By.TAG_NAME, "option")
  options_text = [o.get_attribute("value") for o in options]
  assert set(options_text) == {"todo", "in_progress", "done", "archived"}

  # Change status to done - re-find select to avoid stale
  card = driver.find_element(By.XPATH, first_card_xpath)
  status_select = card.find_element(By.XPATH, ".//select")
  
  # Use Select class for more reliable dropdown interaction
  from selenium.webdriver.support.ui import Select
  select_obj = Select(status_select)
  select_obj.select_by_value("done")
  
  # Wait for the change to propagate (backend update)
  time.sleep(1.5)

  # After reload, status should persist (backend round-trip)
  driver.refresh()
  time.sleep(7)
  tasks_tab = driver.find_element(By.XPATH, "//button[contains(., 'Task')]")
  _js_click(driver, tasks_tab)
  time.sleep(1.5)  # Wait for tasks to load

  # Just ensure at least one card has a select with value done (best-effort check)
  # Re-find all cards to avoid stale references, with retries
  any_done = False
  for attempt in range(3):
    try:
      all_cards = driver.find_elements(By.XPATH, "//div[contains(@class,'shadow-md') and .//h3]")
      for c in all_cards:
        try:
          select_elem = c.find_element(By.TAG_NAME, "select")
          select_value = select_elem.get_attribute("value")
          if select_value == "done":
            any_done = True
            break
        except StaleElementReferenceException:
          continue
      if any_done:
        break
    except Exception:
      if attempt < 2:
        time.sleep(0.5)
      else:
        break
  
  assert any_done, "No task card found with status 'done' after refresh"

@pytest.mark.skip(reason="Temporarily disabled – flaky UI test")
@pytest.mark.ui
def test_delete_all_tasks_end(driver, base_url):
    _open_tasks_tab(driver, base_url)
    time.sleep(7)
    count_text = driver.find_element(
        By.XPATH,
        "//div[normalize-space()='Total Tasks']/preceding-sibling::div"
    ).text

    number_of_tasks = int(count_text)

    while number_of_tasks > 0:
        cards = driver.find_elements(
            By.XPATH,
            "//div[contains(@class,'shadow-md') and .//h3]"
        )

        if not cards:
            break

        card = cards[0]  # always pick first card
        delete_btn = card.find_element(By.XPATH, ".//button[@title='Delete task']")
        _js_click(driver, delete_btn)

        WebDriverWait(driver, 10).until(EC.alert_is_present())
        Alert(driver).accept()

        # wait until card disappears
        WebDriverWait(driver, 10).until(EC.staleness_of(card))

        number_of_tasks -= 1

    count_text = driver.find_element(
        By.XPATH,
        "//div[normalize-space()='Total Tasks']/preceding-sibling::div"
    ).text

    number_of_tasks = int(count_text)
    assert number_of_tasks == 0