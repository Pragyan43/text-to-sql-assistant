\# Olist Brazilian E-commerce Database (DuckDB)



Data covers orders from late 2016 to Oct 2018. 2016 is sparse and the last

months of 2018 are incomplete, so be careful with year-over-year comparisons.



\## Tables



customers(customer\_id, customer\_unique\_id, customer\_zip\_code\_prefix, customer\_city, customer\_state)

\- customer\_id is unique PER ORDER. customer\_unique\_id identifies the real person.

\- To count customers or repeat buyers, use COUNT(DISTINCT customer\_unique\_id).



orders(order\_id, customer\_id, order\_status, order\_purchase\_timestamp, order\_approved\_at,

&#x20;      order\_delivered\_carrier\_date, order\_delivered\_customer\_date, order\_estimated\_delivery\_date)

\- order\_status values: delivered, shipped, canceled, unavailable, invoiced, processing, created, approved.

\- Timestamps are TIMESTAMP type. Use date\_trunc('month', order\_purchase\_timestamp) for monthly trends.



order\_items(order\_id, order\_item\_id, product\_id, seller\_id, shipping\_limit\_date, price, freight\_value)

\- One row per item in an order. An order can have several rows.



order\_payments(order\_id, payment\_sequential, payment\_type, payment\_installments, payment\_value)

\- One order can have several payment rows (installments, vouchers, multiple methods).

\- payment\_type values: credit\_card, boleto, voucher, debit\_card, not\_defined.



order\_reviews(review\_id, order\_id, review\_score, review\_comment\_title, review\_comment\_message,

&#x20;             review\_creation\_date, review\_answer\_timestamp)

\- review\_score is 1 to 5. A few orders have more than one review.



products(product\_id, product\_category\_name, product\_name\_lenght, product\_description\_lenght,

&#x20;        product\_photos\_qty, product\_weight\_g, product\_length\_cm, product\_height\_cm, product\_width\_cm)

\- Category names are in Portuguese. The column names "lenght" are misspelled in the data; use them as written.



category\_translation(product\_category\_name, product\_category\_name\_english)

\- Join to products on product\_category\_name to get English category names.



sellers(seller\_id, seller\_zip\_code\_prefix, seller\_city, seller\_state)







\## Joins

\- orders.customer\_id = customers.customer\_id

\- order\_items.order\_id = orders.order\_id

\- order\_items.product\_id = products.product\_id

\- order\_items.seller\_id = sellers.seller\_id

\- order\_payments.order\_id = orders.order\_id

\- order\_reviews.order\_id = orders.order\_id

\- products.product\_category\_name = category\_translation.product\_category\_name



\## Business definitions (glossary)

\- Revenue = SUM(order\_items.price), excluding orders whose status is 'canceled' or 'unavailable'.

&#x20; Do NOT add freight unless the user asks for "revenue including shipping".

\- Order count = COUNT(DISTINCT order\_id).

\- Status filter: exclude orders with status 'canceled' or 'unavailable' ONLY for

&#x20; revenue, sales, "products sold" and average-order-value questions.

&#x20; For plain counts or totals of a table's rows, or whenever the user says "all",

&#x20; do NOT filter by order status.

\- "Products sold" = products in orders whose status is not 'canceled' or 'unavailable'.

\- Average order value = revenue / number of distinct orders.

\- Late delivery = order\_delivered\_customer\_date > order\_estimated\_delivery\_date

&#x20; (only for orders with a non-null delivered date).

\- Delivery time (days) = date\_diff('day', order\_purchase\_timestamp, order\_delivered\_customer\_date).

\- Repeat customer = a customer\_unique\_id with more than one distinct order\_id.

\- "Category" means the English name from category\_translation unless the user asks otherwise.



\## Pitfalls

\- Joining order\_items to order\_payments multiplies rows and double counts money.

&#x20; Never sum price and payment\_value in the same query without aggregating first.

\- Use payment\_value only for questions about payments or payment methods.

\- Always use the English category name in results shown to the user.

