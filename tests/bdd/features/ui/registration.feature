Feature: Self-registration
  As a visitor
  I want to create my own account
  So that I can use the inventory application

  Background:
    Given I am not logged in
    And I am on the registration page

  @smoke
  Scenario: A new user registers and logs in
    When I register a new user
    Then I am on the login page
    And I see the message "Registration successful. Please log in."
    When I log in as the new user
    Then the navigation bar shows the new user's name

  Scenario Outline: The registration form validates its fields
    When I register a new user whose "<field>" is "<value>"
    Then I am still on the registration page
    And the "<field>" field shows the error "<message>"

    Examples:
      | field            | value            | message                                                  |
      | Confirm password | Different-Pass-1 | Passwords do not match                                   |
      | Password         | short1           | Password must be at least 8 characters                   |
      | Password         | lettersonly      | Password must contain at least one letter and one number |
      | Email            | not-an-email     | Enter a valid email address                              |
      | Full name        | A                | Full name must be at least 2 characters                  |

  Scenario: An email address can only be registered once
    Given a user account created for this scenario
    When I register a new user with that user's email
    Then the "Email" field shows the error "A user with this email already exists"
