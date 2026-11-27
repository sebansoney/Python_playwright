Feature: Login and logout
  As a registered user of the inventory application
  I want to sign in and out
  So that only authenticated people can see and change data

  Accounts are referred to by role ("admin", "user"); their passwords come from .env.

  @smoke
  Scenario: Admin logs in with valid credentials
    Given I am not logged in
    And I am on the login page
    When I log in with the "admin" account
    Then I see the dashboard greeting "Welcome, Admin User!"
    And the navigation bar shows "Admin User" with the role "admin"

  @smoke
  Scenario: A wrong password is rejected
    Given I am not logged in
    And I am on the login page
    When I log in with the "admin" account email and the password "Wrong-Password-1"
    Then I see the login error "Invalid email or password"
    And I am still on the login page
    And the email field still holds the "admin" account email
    And the password field is empty

  Scenario: Submitting an empty form shows required-field messages
    Given I am not logged in
    And I am on the login page
    When I submit the login form without entering anything
    Then the form shows these errors:
      | field    | message              |
      | Email    | Email is required    |
      | Password | Password is required |
    And no login error is shown

  Scenario: A disabled account cannot log in
    Given I am not logged in
    And I am on the login page
    When I log in as "disabled.user@example.test" with the "user" account password
    Then I see the login error "Account is disabled"

  @sanity
  Scenario: Logging out ends the session
    Given I am logged in as an admin
    And I am on the dashboard
    When I log out
    Then I am on the login page
    And I see the message "You have been logged out."
    And opening the dashboard sends me back to the login page

  Scenario: A protected page sends me to login and back again
    Given I am not logged in
    When I open "/products?category=Books"
    Then I am on the login page
    When I log in with the "user" account
    Then the address is "/products?category=Books"
