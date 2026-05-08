import time
import base64
import actions.constants as constants
import os
import pyautogui
from datetime import date

from pywinauto import Desktop
from selenium import webdriver
from selenium.common import TimeoutException, NoSuchElementException, StaleElementReferenceException, \
    NoAlertPresentException
from selenium.webdriver.common.alert import Alert
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from threading import Thread
from selenium.webdriver.chrome.service import Service
import subprocess
import win32gui, win32con  # Requires pywin32 (pip install pywin32)

def run_hidden(exe_path, args):
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = win32con.SW_HIDE
    subprocess.Popen([exe_path, args], startupinfo=startupinfo)




class Submit(webdriver.Chrome):
    # add driver 
    def __init__(self, driver_path=r"", detach=False, silent=True):
        self.driver_path = driver_path
        self.detach = detach
        os.environ['PATH'] += self.driver_path
        service = None
        # Prevent automatic closing if needed
        options = webdriver.ChromeOptions()
        options.add_experimental_option("detach", detach)  # Keeps browser open
        if silent:
            options.add_argument("--headless=new")
            options.add_argument("--log-level=3")  # Suppress logs (INFO=0, WARNING=1, ERROR=3)
            # undetected-chromedriver
            options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64)")
            options.add_argument("--disable-blink-features=AutomationControlled")
            service = Service(service_args=['--silent'])  # ChromeDriver silent mode
        super(Submit, self).__init__(options=options, service=service)
        self.implicitly_wait(10)
        self.maximize_window()

    def __exit__(self, exc_type, exc_val, exc_tb):
        if not self.detach:
            self.quit()

    def login(self, username, password, encoding=True):
        # decode password
        if encoding:
            password = base64.b64decode(password).decode("utf-8")

        self.get(constants.LOGIN_URL)
        #assert "Sign in" in self.title
        username_field = self.find_element(By.ID, "userNameInput")
        username_field.send_keys(username)
        # password
        password_field = self.find_element(By.ID, "passwordInput")
        password_field.send_keys(password)

        #submitButton
        submit_button = self.find_element(By.ID, "submitButton")
        submit_button.click()
        # id: agree_button
        try:
            agree_on_cookies = self.find_element(By.ID, "agree_button")
            agree_on_cookies.click()
        except NoSuchElementException:
            pass
        # find calendar
        calendar_button = self.find_element(By.CSS_SELECTOR, "a[href*='/webapps/blackboard/execute/viewCalendar?']")
        calendar_button.click()

    def find_assignment(self, assignment_name, collector_mode=False):




        #find assignment from today and after
        # today = self.find_element(By.CSS_SELECTOR, "td[class*='fc-today']")
        # today_str=today.text
        # today_number = int((today_str[0]+today_str[1]).strip())
        today_formatted = date.today().strftime("%d/%m/%Y")
        day = int(today_formatted.split("/")[0])
        month = int(today_formatted.split("/")[1])
        #search for assignment
        assignment_list = self.find_elements(By.CLASS_NAME, "fc-event-title")
        assignment_deadline_list = self.find_elements(By.CSS_SELECTOR, "div.fc-event-inner span.hideoff")
        texts = [ el.get_attribute("innerHTML")
         for el in assignment_deadline_list]

        tracker = 0
        found_arr = dict()
        for assignment in assignment_list:

            # extract/convert to int :: format Monday, March 31, 2025
            try:
                deadline_month = constants.MONTHS_ARR[texts[tracker].split(',')[1].strip().split(' ')[0]]
            except KeyError:
                deadline_month = None  # or some default value
                print(f"Warning: Unknown month '{deadline_month}'")

            # extract day from format Monday, March 31, 2025
            deadline_day = int(texts[tracker].split(",")[1].strip().split(" ")[1].strip())

            # Only find assignment that are relevant to today's date
            if deadline_month == month and deadline_day >= day:
                if assignment.text.__contains__(assignment_name):
                    score = self.match_score(assignment.text, assignment_name)
                    assignment.click()
                    course_info = self.find_element(By.CSS_SELECTOR, "span#eventtype")
                    text_info = course_info.get_attribute("innerHTML")
                    close_button = self.find_element(By.CSS_SELECTOR, "button.ui-button span.ui-button-icon")
                    close_button.click()
                    if not collector_mode:
                        print(f"Assignment found: {assignment.text} -> {text_info} with match score {score}")
                    found_arr.update({assignment: score})
                else:
                    pass
            elif deadline_month > month:
                if assignment.text.__contains__(assignment_name):
                    score = self.match_score(assignment.text, assignment_name)
                    assignment.click()
                    course_info = self.find_element(By.CSS_SELECTOR, "span#eventtype")
                    text_info = course_info.get_attribute("innerHTML")
                    close_button = self.find_element(By.CSS_SELECTOR, "button.ui-button span.ui-button-icon")
                    close_button.click()
                    if not collector_mode:
                        print(f"Assignment found: {assignment.text} -> {text_info} with match score {score}")
                    found_arr.update({assignment: score})
                else:
                    pass
            else:
                pass
            tracker+=1
        if collector_mode:
            return found_arr.keys()
        else:
            if found_arr.__len__() == 1:
                a, score = found_arr.popitem()
                a.click()
            elif found_arr.__len__() >= 2:
                best_score = 0
                chosen_assignment = None
                for a, score in found_arr.items():
                    if score > best_score:
                        chosen_assignment = a
                    else:
                        pass
                chosen_assignment.click()
            else:
                print("No assignments found")
            go_to_course = self.find_element(By.CSS_SELECTOR, "a#gotocourseobjectlink")
            go_to_course.click()

    def is_submitted(self):
        try:
            self.find_element(By.CSS_SELECTOR, "input[name*='bottom_إرسال']")
            return False
        except NoSuchElementException:
            pass
        #"input[name*='bottom_متابعة']"
        try:
            draft_icon = self.find_element(By.CSS_SELECTOR, "img.gradeStatus")
            draft_icon = draft_icon.get_attribute("title")
            if draft_icon.__contains__('المحاولة قيد التقدم'):
                contine_button = self.find_element(By.CSS_SELECTOR, "input[name*='bottom_متابعة']")
                contine_button.click()
                return False
        except NoSuchElementException:
            pass

        return True


    def submit(self, file_path, scheduled_time=False, purge=False):
        if scheduled_time:
            pass
        else:
            if self.is_submitted():
                exit(1)
            else:

                download_file_button = self.find_element(By.CSS_SELECTOR, "h4#subSteptitle21")
                #smooth scroll

                self.execute_script("""
                    const element = arguments[0];
                    const elementRect = element.getBoundingClientRect();
                    const absoluteElementTop = elementRect.top + window.pageYOffset;
                    const topOffset = 0;  // 0 = exact top of screen

                    window.scrollTo({
                        top: absoluteElementTop - topOffset,
                        behavior: 'smooth'
                    });
                """, download_file_button)

                time.sleep(0.3)
                download_file_button.click()
                time.sleep(0.3)
                comments_button = self.find_element(By.CSS_SELECTOR, "h4#subSteptitle22")
                #scroll down and w8 a little
                self.execute_script("""
                                    const element = arguments[0];
                                    const elementRect = element.getBoundingClientRect();
                                    const absoluteElementTop = elementRect.top + window.pageYOffset;
                                    const topOffset = 0;  // 0 = exact top of screen

                                    window.scrollTo({
                                        top: absoluteElementTop - topOffset,
                                        behavior: 'smooth'
                                    });
                                """, comments_button)
                time.sleep(0.3)
                if purge:
                    #find already uploaded files
                    remove_files = self.find_elements(By.CSS_SELECTOR, "tbody#newFile_table_body a")
                    for remove_file in remove_files:
                        if remove_file.get_attribute("innerHTML").__contains__("تحديد للإزالة"):
                            remove_file.click()
                        else:
                            pass

                # upload a local file newFile_localBrowse
                upload_file_button = self.find_element(By.CSS_SELECTOR, "input#newFile_localBrowse")
                upload_file_button.click()
                time.sleep(3)
                # upload file thru autoit.exe
                run_hidden("C:\\Users\\user1\\Desktop\\CTF\\personal_scripts\\tools\\blackboard_bot\\actions\\file_upload.exe", file_path)
                time.sleep(1)
                save_draft_button = self.find_element(By.CSS_SELECTOR, "input[name*='bottom_حفظ مسودة']")
                save_draft_button.click()
                alert = Alert(self)
                try:
                    if alert.text.__contains__("يوجد ملف بنفس الاسم بالفعل"):
                        alert.accept()
                        print("The File is already uploaded as a draft.")

                except NoAlertPresentException:
                    pass
                try:
                    if self.find_element(By.XPATH, "//*[@id='goodMsg1']") and self.find_element(By.PARTIAL_LINK_TEXT, (file_path.split('\\')[-1])):
                        print("Submitted successfully")
                        exit(0)
                except NoAlertPresentException:
                    print("Submit was unsuccessfully...Quitting")
                    exit(1)

    def match_score(self, string, substring):
        length_of_string = len(string)
        length_of_substring = len(substring)
        if length_of_string == length_of_substring:
            return 100
        elif length_of_string > length_of_substring:
            score= (length_of_substring/length_of_string)*100
            return score
        else:
            return 0

    def to_be_submitted(self):
        to_be_submitted = list(self.find_assignment("", True))

        length = len(to_be_submitted)

        for i in range(length):
            if i != 0:
                to_be_submitted = list(self.find_assignment("", True))
            if i >= len(to_be_submitted):
                pass
            try:
                assignment = to_be_submitted[i]
                # Open assignment in new tab
                assignment.click()
                go_to_course = self.find_element(By.CSS_SELECTOR, "a#gotocourseobjectlink")
                course_name = self.find_element(By.CSS_SELECTOR, "span#eventtype")
                course_name = course_name.get_attribute("innerHTML").split('(')[0].strip()
                go_to_course.click()
                if not self.is_submitted():
                    deadline = self.find_element(By.CSS_SELECTOR, "div.metaField").text
                    print(f"course name: {course_name}, deadline: {deadline}")

                else:
                    self.back()
                    pass
                i+=1
            except StaleElementReferenceException:
                pass




