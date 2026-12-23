# User story: Login

As a registered shopper on https://www.saucedemo.com,
I want to log in with my username and password,
so that I can see the product inventory.

Acceptance criteria:
1. Valid username and password (standard_user / secret_sauce) opens the inventory page.
2. A wrong password shows the error "Username and password do not match".
3. An empty username shows "Username is required".
4. An empty password shows "Password is required".
5. A locked user (locked_out_user) sees "Sorry, this user has been locked out."
