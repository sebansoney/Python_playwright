Feature: Browser capabilities
  As a tester
  I want to cover downloads, uploads, frames, pop-ups, tabs and delayed content
  So that the framework is proven on the hard parts of real web applications

  Rule: Files

    Scenario: Exporting products downloads a valid CSV file
      Given I am logged in as an admin
      And I am on the tools page
      When I export the products
      Then the downloaded file is named like "products_<yyyymmdd>.csv"
      And the CSV has the columns "name, sku, category, price, stock, description"
      And the CSV contains the products "EL-1001, BK-2001, TY-6002"
      And the CSV row for "EL-1001" has the name "Wireless Mouse" and the price "24.99"

    Scenario: Importing a CSV reports partial success
      Given I am logged in as an admin
      And a CSV file with one valid product and one product priced at -5 in category "Cars"
      And I am on the tools page
      When I import that CSV file
      Then the import summary is "Imported 1 product, 1 row rejected."
      And the rejected rows list CSV line 3 with "Price must be greater than 0"
      And only the valid product was stored

    Scenario: Importing a file that is not CSV is rejected
      Given I am logged in as an admin
      And I am on the tools page
      When I import the test file "images/avatar.png"
      Then the import error is "Only .csv files are supported"

    Scenario: Uploading a profile picture shows it
      Given a user account created for this scenario
      And I am logged in as that user
      And I am on my profile page
      And no profile picture is shown
      When I upload the profile picture "images/avatar.png"
      Then I see the message "Profile picture updated."
      And the profile picture is shown and really loaded

    Scenario: Uploading a file that is not an image is rejected
      Given a user account created for this scenario
      And I am logged in as that user
      And I am on my profile page
      When I upload the profile picture "images/not_an_image.txt"
      Then the avatar error is "Avatar must be a PNG or JPEG image"

  Rule: Frames, windows and dynamic content

    Scenario: The help iframe contact form sends a message
      Given I am logged in as an admin
      And I am on the tools page
      When I send "I need help with exports" through the help contact form
      Then the help frame confirms "Thanks! Your message has been sent."

    Scenario: Help opens in a pop-up window
      Given I am logged in as an admin
      And I am on the tools page
      When I open help in a pop-up window
      Then the pop-up title starts with "Help center"
      And expanding "How do I export data?" in the pop-up shows "Export products (CSV)"
      And after closing the pop-up the tools page is unaffected

    Scenario: Viewing a product opens it in a new tab
      Given I am logged in as an admin
      And a product priced at 19.9 exists
      And I am on the products page
      When I view that product in a new tab
      Then the new tab shows the product's name, SKU and the price "19.90"
      And 2 tabs are open

    Scenario: Notifications load after a delay without fixed waits
      Given I am logged in as an admin
      And I am on the tools page
      And no notifications are shown
      When I load the notifications
      Then the notification status is "3 notifications loaded"
      And these notifications are shown:
        | notification                          |
        | Weekly inventory report is available  |
        | 5 products are running low on stock   |
        | Nightly backup completed              |
      And the load button is enabled again
