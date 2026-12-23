import pytest 
from playwright.sync_api import expect 
from pages.login_page import LoginPage 
def test_valid_login(page): 
    lp = LoginPage(page); lp.open() 
    lp.login("standard_user", "secret_sauce") 
    expect(page).to_have_url("https://www.saucedemo.com/inventory.html") 
@pytest.mark.parametrize("user,pwd,msg", [ 
    ("locked_out_user", "secret_sauce", "locked out"), 
    ("standard_user", "wrong", "do not match"), 
    ("", "", "Username is required"), 
    ]) 
def test_invalid_login(page, user, pwd, msg): 
    lp = LoginPage(page); lp.open() 
    lp.login(user, pwd) 
    expect(lp.error).to_contain_text(msg)