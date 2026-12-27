-- Run these queries against companies.sqlite. Amounts are USD as of 2025-12-31.
-- Trace a large buyer's open bills back to the company that issued them.
SELECT s.name AS seller, b.name AS buyer, m.share_pct, i.id, i.issued, i.due,
       i.amount, i.days_late, s.diagnosis
FROM major_customers m
JOIN companies s ON s.id=m.seller_id
JOIN companies b ON b.id=m.customer_id
JOIN invoices i ON i.seller_id=s.id AND i.customer_id=b.id
WHERE s.status='problem'
ORDER BY m.share_pct DESC, i.days_late DESC LIMIT 20;

-- Two-way trading relationships, with separate totals in each direction.
SELECT a.name, b.name, t.forward_sales, t.reverse_sales
FROM reciprocal_trade t
JOIN companies a ON a.id=t.first_company
JOIN companies b ON b.id=t.second_company
ORDER BY t.forward_sales+t.reverse_sales DESC LIMIT 20;

-- Who is responsible for each equipment group?
SELECT c.name, a.name, a.units, a.book_value, e.name, e.role, e.salary
FROM assets a JOIN employees e ON e.id=a.responsible_employee_id
JOIN companies c ON c.id=a.company_id
WHERE c.trade='machine' ORDER BY a.book_value DESC LIMIT 20;

-- All five money columns should agree with the company's JSON aging section.
SELECT c.id,c.name,a.total,a.current_amount,a.late_1_30,a.late_31_60,a.late_61_plus
FROM companies c JOIN aging a ON a.seller_id=c.id
ORDER BY a.late_61_plus DESC LIMIT 20;
