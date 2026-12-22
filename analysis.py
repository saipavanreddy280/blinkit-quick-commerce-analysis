
from generate_data import build_dataset
data = build_dataset()


# 1. DAY PART FUNCTION

def day_part(hour):
    if 6 <= hour <= 10:
        return "Morning"
    elif 11 <= hour <= 15:
        return "Afternoon"
    elif 16 <= hour <= 20:
        return "Evening"
    else:
        return "Late night"


print("\n========== 1. DAY PART TEST ==========")

for hour in [6, 10, 11, 15, 16, 20, 21, 23]:
    print(hour, ":", day_part(hour))

day_mismatch = 0

for order in data["orders"]:
    if order["day_part"] != day_part(order["order_hour"]):
        day_mismatch += 1

print("Day part mismatches:", day_mismatch)


# 2. STORE AND CATEGORY LOOKUPS

print("\n========== 2. STORE LOOKUPS ==========")

cluster_lookup = {}

for cluster in data["clusters"]:
    cluster_lookup[cluster["cluster_id"]] = (
        cluster["cluster_name"], cluster["city"]
    )

store_lookup = {}

for store in data["dark_stores"]:
    cluster_name, city = cluster_lookup[store["cluster_id"]]

    store_lookup[store["store_id"]] = (
        store["store_name"], cluster_name, city
    )

category_lookup = {}

for category in data["categories"]:
    category_lookup[category["category_id"]] = category["category_name"]

used_stores = set()

for order in data["orders"]:
    used_stores.add(order["store_id"])

print("Stores with no orders:")

for store_id in store_lookup:
    if store_id not in used_stores:
        print(store_id, store_lookup[store_id])

print("Total orders loaded:", len(data["orders"]))


# 3. REUSABLE STATISTICS FUNCTION

def segment_stats(rows):
    n = len(rows)

    if n == 0:
        return (0, 0, 0, 0, 0)

    compliant = 0
    total_delivery = 0
    delivery_counts = {}

    for order in rows:
        delivery = order["delivery_minutes"]

        if delivery <= 10:
            compliant += 1

        total_delivery += delivery

        if delivery not in delivery_counts:
            delivery_counts[delivery] = 0

        delivery_counts[delivery] += 1

    compliance_pct = compliant * 100 / n
    mean_delivery = total_delivery / n

    squared_total = 0

    for order in rows:
        difference = order["delivery_minutes"] - mean_delivery
        squared_total += difference ** 2

    std_dev = (squared_total / n) ** 0.5

    highest_frequency = max(delivery_counts.values())
    mode = min(
        value for value in delivery_counts
        if delivery_counts[value] == highest_frequency
    )

    return (
        n,
        round(compliance_pct, 1),
        round(mean_delivery, 2),
        round(std_dev, 2),
        mode
    )


print("\n========== 3. ALL ORDERS STATISTICS ==========")

print(segment_stats(data["orders"]))

flag_mismatch = 0

for order in data["orders"]:
    calculated = 1 if order["delivery_minutes"] <= 10 else 0

    if calculated != order["within_10_min"]:
        flag_mismatch += 1

print("Compliance flag mismatches:", flag_mismatch)


# 4. SEGMENT TABLES

def print_segment_table(title, groups):
    print("\n", title)
    print("{:<32} {:>8} {:>12} {:>12} {:>12} {:>8}".format(
        "Segment", "Orders", "Compliance", "Mean", "Std Dev", "Mode"
    ))

    for name in sorted(groups):
        stats = segment_stats(groups[name])

        print("{:<32} {:>8} {:>11.1f}% {:>12.2f} {:>12.2f} {:>8}".format(
            str(name), stats[0], stats[1], stats[2], stats[3], stats[4]
        ))


hour_groups = {}
cluster_groups = {}
category_groups = {}
daypart_groups = {}

for order in data["orders"]:

    hour = order["order_hour"]
    cluster_name = store_lookup[order["store_id"]][1]
    category_name = category_lookup[order["category_id"]]
    part = day_part(order["order_hour"])

    for groups, key in [
        (hour_groups, hour),
        (cluster_groups, cluster_name),
        (category_groups, category_name),
        (daypart_groups, part)
    ]:
        if key not in groups:
            groups[key] = []

        groups[key].append(order)


print("\n========== 4. SEGMENT TABLES ==========")

print_segment_table("BY HOUR", hour_groups)
print_segment_table("BY CLUSTER", cluster_groups)
print_segment_table("BY CATEGORY", category_groups)
print_segment_table("BY DAY PART", daypart_groups)


# BEST AND WORST HOURS WITH AT LEAST 100 ORDERS

qualified_hours = []

for hour in hour_groups:
    stats = segment_stats(hour_groups[hour])

    if stats[0] >= 100:
        qualified_hours.append((hour, stats))

worst_hour = min(qualified_hours, key=lambda x: x[1][1])
best_hour = max(qualified_hours, key=lambda x: x[1][1])

print("\nWorst hour:", worst_hour)
print("Best hour:", best_hour)


# 5. CLUSTER AND DAY PART CELLS

print("\n========== 5. BOTTLENECK CELLS ==========")

cells = {}

for cluster in data["clusters"]:
    for part in ["Morning", "Afternoon", "Evening", "Late night"]:
        cells[(cluster["cluster_name"], part)] = []

for order in data["orders"]:
    cluster_name = store_lookup[order["store_id"]][1]
    part = day_part(order["order_hour"])

    cells[(cluster_name, part)].append(order)


print("\nALL 32 CELLS")

for cell in sorted(cells):
    print(cell, segment_stats(cells[cell]))


qualifying_cells = []

for cell in cells:
    if len(cells[cell]) >= 100:
        qualifying_cells.append(cell)

print("\nQualifying cells:", len(qualifying_cells))


# FIND THREE WORST CELLS

remaining_cells = qualifying_cells.copy()
bottlenecks = []

for rank in range(1, 4):
    worst = min(
        remaining_cells,
        key=lambda cell: segment_stats(cells[cell])[1]
    )

    bottlenecks.append(worst)
    remaining_cells.remove(worst)

    late_count = 0

    for order in cells[worst]:
        if order["delivery_minutes"] > 10:
            late_count += 1

    print("\nRank:", rank)
    print("Cell:", worst)
    print("Statistics:", segment_stats(cells[worst]))
    print("Late orders:", late_count)


# LOWEST COMPLIANCE CELL BELOW 100 ORDERS

non_qualifying = []

for cell in cells:
    if len(cells[cell]) < 100:
        non_qualifying.append(cell)

if non_qualifying:
    lowest_small_cell = min(
        non_qualifying,
        key=lambda cell: segment_stats(cells[cell])[1]
    )

    print("\nLowest non-qualifying cell:")
    print(lowest_small_cell)
    print("Orders:", len(cells[lowest_small_cell]))
    print("Statistics:", segment_stats(cells[lowest_small_cell]))


# 7. STAGE AND CATEGORY ANALYSIS

print("\n========== 7. STAGE AND CATEGORY ANALYSIS ==========")

all_orders = data["orders"]

all_pick_mean = sum(o["pick_minutes"] for o in all_orders) / len(all_orders)
all_ride_mean = sum(o["ride_minutes"] for o in all_orders) / len(all_orders)

print("Overall pick mean:", round(all_pick_mean, 2))
print("Overall ride mean:", round(all_ride_mean, 2))

for cell in bottlenecks:

    rows = cells[cell]

    pick_mean = sum(o["pick_minutes"] for o in rows) / len(rows)
    ride_mean = sum(o["ride_minutes"] for o in rows) / len(rows)

    pick_excess = pick_mean - all_pick_mean
    ride_excess = ride_mean - all_ride_mean

    if pick_excess >= 0.5 and pick_excess > ride_excess:
        stage = "picking"
    elif ride_excess >= 0.5 and ride_excess > pick_excess:
        stage = "riding"
    else:
        stage = "neither"

    print("\nCell:", cell)
    print("Pick mean:", round(pick_mean, 2))
    print("Ride mean:", round(ride_mean, 2))
    print("Pick excess:", round(pick_excess, 2))
    print("Ride excess:", round(ride_excess, 2))
    print("Slow stage:", stage)

    cell_compliance = segment_stats(rows)[1]
    category_driven = False

    for category_id in category_lookup:

        category_rows = []

        for order in rows:
            if order["category_id"] == category_id:
                category_rows.append(order)

        if len(category_rows) >= 20:

            category_stats = segment_stats(category_rows)
            gap = cell_compliance - category_stats[1]

            print(
                "Category:", category_lookup[category_id],
                "| Orders:", len(category_rows),
                "| Compliance:", category_stats[1],
                "| Gap:", round(gap, 1)
            )

            if gap >= 20:
                category_driven = True

                other_rows = []

                for order in rows:
                    if order["category_id"] != category_id:
                        other_rows.append(order)

                category_pick_mean = sum(
                    o["pick_minutes"] for o in category_rows
                ) / len(category_rows)

                if other_rows:
                    other_pick_mean = sum(
                        o["pick_minutes"] for o in other_rows
                    ) / len(other_rows)
                else:
                    other_pick_mean = 0

                print("Category pick mean:", round(category_pick_mean, 2))
                print("Other orders pick mean:", round(other_pick_mean, 2))

    print("Category-driven:", "yes" if category_driven else "no")


# 8. WEEKLY DECLINE ANALYSIS

print("\n========== 8. WEEKLY DECLINE ANALYSIS ==========")

bottleneck_set = set(bottlenecks)

cities = ["Mumbai", "Bengaluru"]

for city in cities:

    city_orders = []
    outside_orders = []

    for order in all_orders:

        cluster_name = store_lookup[order["store_id"]][1]
        order_city = store_lookup[order["store_id"]][2]
        cell = (cluster_name, day_part(order["order_hour"]))

        if order_city == city:
            city_orders.append(order)

            if cell not in bottleneck_set:
                outside_orders.append(order)

    def weekly_stats(rows, weeks):
        selected = []

        for order in rows:
            if order["order_week"] in weeks:
                selected.append(order)

        stats = segment_stats(selected)

        return stats[0], stats[1]

    all_early = weekly_stats(city_orders, [1, 2])
    all_late = weekly_stats(city_orders, [7, 8])

    outside_early = weekly_stats(outside_orders, [1, 2])
    outside_late = weekly_stats(outside_orders, [7, 8])

    all_fall = all_early[1] - all_late[1]
    outside_fall = outside_early[1] - outside_late[1]

    print("\nCITY:", city)

    print("All orders weeks 1-2:", all_early)
    print("All orders weeks 7-8:", all_late)
    print("All orders compliance fall:", round(all_fall, 1))

    print("Outside bottlenecks weeks 1-2:", outside_early)
    print("Outside bottlenecks weeks 7-8:", outside_late)
    print("Outside bottlenecks compliance fall:", round(outside_fall, 1))

    print("Fall removed by bottlenecks:", round(all_fall - outside_fall, 1))


print("\n========== ANALYSIS COMPLETED ==========")
