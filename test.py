from cheackRules import check_name

for n in ["total", "data", "list2", "total_price", "TotalPrice"]:
    print(n, check_name(n, "test.Java"))