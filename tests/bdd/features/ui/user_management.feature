Feature: User management
  As an administrator
  I want to create, change and remove user accounts
  So that the right people have the right access

  @smoke
  Scenario: Admin creates a user
    Given I am logged in as an admin
    And I am on the users page
    When I add a new user with the role "user" and the phone "+44 20 7946 0000"
    Then I see the message "User created successfully."
    And searching for the new user shows:
      | column | value             |
      | Name   | <the user's name> |
      | Role   | user              |
      | Status | Active            |

  Scenario: Admin promotes and deactivates a user
    Given I am logged in as an admin
    And a user account created for this scenario
    And I am on the users page
    When I edit that user: rename them, make them an "admin" and deactivate them
    Then I see the message "User updated successfully."
    And searching for that user shows:
      | column | value                    |
      | Name   | <the user's name> Edited |
      | Role   | admin                    |
      | Status | Inactive                 |
    And the stored user has the role "admin" and is inactive

  Scenario: Admin deletes a user after confirming
    Given I am logged in as an admin
    And a user account created for this scenario
    And I am on the users page
    When I delete that user and confirm the dialog
    Then I see the message "User deleted successfully."
    And the dialog asked "Delete user <the user's name>? This cannot be undone."
    And searching for that user finds nobody

  Scenario: The new-user form requires all mandatory fields
    Given I am logged in as an admin
    And I am on the users page
    When I save an empty new-user form
    Then the form shows these errors:
      | field     | message               |
      | Full name | Full name is required |
      | Email     | Email is required     |
      | Password  | Password is required  |

  @sanity
  Scenario: A standard user cannot open user management
    Given I am logged in as a standard user
    When I open the users page directly
    Then the response status is 403
    And the page heading is "Access denied"
    And the navigation bar has no "Users" link
