Feature: Product catalogue
  As an administrator
  I want to find, add, change and remove products
  So that the catalogue matches what we sell

  Search and filter scenarios read the seeded reference data but check properties of the
  results (every row matches) instead of exact totals, because other tests may add
  products at the same time.

  Background:
    Given I am logged in as an admin
    And I am on the products page

  Rule: Finding products

    @smoke
    Scenario: Search products by name
      When I search for "Wireless Mouse"
      Then the product "EL-1001" is listed
      And every listed product name contains "wireless mouse"

    Scenario: A search without matches shows an empty state
      When I search for "no-such-product-zzz"
      Then 0 products are found
      And I see the empty-state text "No products match your filters."

    @smoke
    Scenario: Filter by category and stock, sorted by price
      When I apply these filters:
        | filter        | value               |
        | Category      | Electronics         |
        | In stock only | yes                 |
        | Sort by       | Price (low to high) |
      Then the product "EL-1001" is listed
      And the product "EL-1003" is not listed
      And every listed product has the category "Electronics"
      And every listed product is in stock
      And the listed prices are in ascending order

    Scenario: Filter by price range
      When I apply these filters:
        | filter    | value |
        | Min price | 20    |
        | Max price | 40    |
      Then at least one product is listed
      And every listed price is between 20 and 40

    Scenario: A minimum price above the maximum price is rejected
      When I apply these filters:
        | filter    | value |
        | Min price | 100   |
        | Max price | 10    |
      Then I see the filter error "Minimum price cannot be greater than maximum price"

  Rule: Maintaining products

    @smoke
    Scenario: Add a product
      When I add a new product with:
        | field    | value  |
        | Category | Sports |
        | Price    | 42.5   |
        | Stock    | 7      |
      Then I see the message "Product created successfully."
      And searching for the new product shows:
        | column   | value               |
        | Name     | <the product name>  |
        | Category | Sports              |
        | Price    | 42.50               |
        | Stock    | 7                   |

    Scenario: The product form validates its fields
      When I add a new product with:
        | field | value    |
        | Name  | X        |
        | SKU   | bad sku! |
        | Price | 0        |
        | Stock | -1       |
      Then the form shows these errors:
        | field | message                                               |
        | Name  | Name must be at least 2 characters                    |
        | SKU   | SKU must be 3-20 characters: letters, digits or dashes |
        | Price | Price must be greater than 0                          |
        | Stock | Stock must be at least 0                              |

    Scenario: A SKU can only be used once
      Given a product exists
      When I add a new product with the existing product's SKU
      Then the "SKU" field shows the error "A product with this SKU already exists"

    @smoke
    Scenario: Edit a product's price and stock
      Given a product exists with:
        | field    | value |
        | Category | Home  |
        | Price    | 10.0  |
        | Stock    | 5     |
      When I open the product for editing
      Then the "Price" field holds "10.00"
      When I change "Price" to "12.99" and "Stock" to "0" and save
      Then I see the message "Product updated successfully."
      And searching for the product shows:
        | column | value        |
        | Price  | 12.99        |
        | Stock  | Out of stock |
      And the stored product has price 12.99 and stock 0

    @smoke
    Scenario: Delete a product after confirming
      Given a product exists
      When I delete the product and confirm the dialog
      Then I see the message "Product deleted successfully."
      And the dialog asked "Delete product <the product name>? This cannot be undone."
      And the product no longer exists

    Scenario: Cancelling the delete dialog keeps the product
      Given a product exists
      When I delete the product and cancel the dialog
      Then the dialog was shown
      And the product is still listed
      And the product still exists
