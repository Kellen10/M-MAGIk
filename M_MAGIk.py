import random
import matplotlib.pyplot as plt
import numpy as np
import math


total_kcovered_points = 0
total_covered_points = 0
total_displacement = 0  # tracks cumulative movement cost


# sensor class
class Sensor:
    def __init__(self, x, y, sensing_range, com_range):
        self.x = x
        self.y = y
        self.sensing_range = sensing_range
        self.com_range = com_range
        self.active = True
        self.origin_x = x  # track original position for displacement cost
        self.origin_y = y

    # moves sensor to its position + dx and dy
    def move(self, dx, dy):
        # change sensors location 
        self.x += dx
        self.y += dy

    # determines if a point is in sensors sensing range
    def is_point_covered(self, px, py):
        distance = ((self.x - px)**2 + (self.y - py)**2)**0.5
        return distance <= self.sensing_range

    # determines if a sensor is in sensors communication range
    def is_neighbor(self, other_sensor_x, other_sensor_y):
        distance = ((self.x - other_sensor_x)**2 + (self.y - other_sensor_y)**2)**0.5
        return distance <= self.com_range

    # total displacement from original position
    def displacement(self):
        return math.sqrt((self.x - self.origin_x)**2 + (self.y - self.origin_y)**2)


#environment class
class Environment:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.grid = np.zeros((height, width))
        self.sensor_list = []
        self.active_sensor_count = 0
        self.active_sensor_list = []


    # adds sensor to environment
    def add_sensor(self, sensor, k):
        global total_covered_points
        global total_kcovered_points
        self.active_sensor_count += 1
        self.active_sensor_list.append(sensor)

        # increment the value of the grid cells within a sensors sensing range
        for i in range(int(max(0, sensor.y - sensor.sensing_range)), int(min(self.height, sensor.y + sensor.sensing_range))):
            for j in range(int(max(0, sensor.x - sensor.sensing_range)), int(min(self.width, sensor.x + sensor.sensing_range))):
                if sensor.is_point_covered(j, i):
                    # if point is k-covered don't add anything, if it is anything else add to the point
                    if self.grid[i][j] != k:
                        self.grid[i][j] += 1
                        # increment total point coverage
                        total_covered_points += 1
                        


# calculates connectivity. Divides number of connected 
# components by the number of active sensors to calculate
# a connectivity score. Best score is when active sensors
# = # of connected sensors, which will be 1.0
def calculate_connectivity_score(sensors, com_range):
    num_active_sensors = 0
    active_sensors = []

    for sensor in sensors:
        if sensor.active:
            active_sensors.append(sensor)
            num_active_sensors += 1
    
    if num_active_sensors == 0:
        return 0
    
    # build graph
    graph = {sensor: [] for sensor in active_sensors}
    
    for i in range(num_active_sensors):
        for j in range(i + 1, num_active_sensors):
            sensor = active_sensors[i]
            other_sensor = active_sensors[j]
            # find distance between two sensors
            distance = math.sqrt((sensor.x - other_sensor.x)**2 + (sensor.y - other_sensor.y)**2)
            # if in eachothers communication range connect them
            if distance <= com_range:
                graph[sensor].append(other_sensor)
                graph[other_sensor].append(sensor)
    
    visited = {sensor: False for sensor in active_sensors}
    
    # DFS
    def dfs(sensor):
        stack = [sensor]
        while stack:
            current = stack.pop()
            if not visited[current]:
                visited[current] = True
                for neighbor in graph[current]:
                    if not visited[neighbor]:
                        stack.append(neighbor)
    
    # run DFS
    dfs(active_sensors[0])
    
    connected_sensors = sum(1 for sensor in active_sensors if visited[sensor])
    connectivity_score = connected_sensors / num_active_sensors
    
    return connectivity_score


def eval_genomes(initial_sol, k, d_max):
    global total_covered_points
    global total_kcovered_points

    best_scenario = initial_sol
    best_fitness = calculate_fitness(initial_sol.sensor_list, initial_sol, k)

    mutationRepeatLimit = 5
    mutation_rate = 0.05
    gen_count = 0
    
    # itereate through all solutions
    while mutation_rate > 0: 
        gen_count += 1

        for solution in range(10*math.ceil((math.log(len(best_scenario.sensor_list))))):
            total_kcovered_points = 0
            total_covered_points = 0
        
            # copy the universal best solution to an environment
            environment = Environment(best_scenario.height, best_scenario.width)
            for sensor in best_scenario.sensor_list:
                new_sensor = Sensor(sensor.x, sensor.y, sensor.sensing_range, sensor.com_range)
                new_sensor.active = sensor.active
                new_sensor.origin_x = sensor.origin_x  # preserve displacement tracking
                new_sensor.origin_y = sensor.origin_y
                environment.sensor_list.append(new_sensor)
                if new_sensor.active:
                    environment.active_sensor_list.append(new_sensor)


            # mutate (now includes MOVE)
            mutate_sensors(environment, mutation_rate, k, d_max)

            # do changes to current environment
            for sensor in environment.sensor_list:
                if sensor.active:
                    environment.add_sensor(sensor, k)

            # compare fitness of current to best
            genome_fitness = calculate_fitness(environment.sensor_list, environment, k)

            if genome_fitness > best_fitness:
                best_fitness = genome_fitness
                best_scenario = environment

        if gen_count % mutationRepeatLimit == 0:
            mutation_rate = (math.ceil((mutation_rate - 0.01) * 100))/100

        # reset grid for next round
        best_scenario.grid = np.zeros((best_scenario.height, best_scenario.width))

    print(best_scenario.active_sensor_count)
    return best_scenario


def mutate_sensors(environment, mutation_rate, k, d_max):
    # total mutation budget
    number_mutations = math.ceil(len(environment.sensor_list) * mutation_rate)

    # split budget across ON/OFF and MOVE
    # allocate ~1/3 to MOVE, remainder to ON/OFF (at least 1 each when budget allows)
    num_move = max(1, number_mutations // 3) if number_mutations >= 3 else 0
    num_on_off = number_mutations - num_move

    # --- ON/OFF mutations (original logic, using reduced budget) ---
    threshold = num_on_off / 2 - 1 if num_on_off % 2 == 0 else math.floor(num_on_off / 2)

    random.shuffle(environment.sensor_list)

    num_turned_on = 0

    for selected_sensor in range(num_on_off):
        if num_turned_on < threshold:
            sensor = environment.sensor_list[selected_sensor]
        else:
            # select sensor from active list if at threshold
            if environment.active_sensor_list:
                sensor = environment.active_sensor_list[random.randint(0, len(environment.active_sensor_list) - 1)]
            else:
                break

        # mutate
        sensor.active = not sensor.active

        # if sensor turned ON
        if sensor.active:
            environment.active_sensor_list.append(sensor)
            num_turned_on += 1

        # if sensor turned OFF
        else:
            if sensor in environment.active_sensor_list:
                environment.active_sensor_list.remove(sensor)

    # --- MOVE mutations ---
    if num_move > 0 and environment.active_sensor_list:
        _apply_move_mutations(environment, num_move, k, d_max)

    return environment.sensor_list


def _apply_move_mutations(environment, num_move, k, d_max):
    """Select active sensors and attempt to move them to positions that
    improve under-covered area without breaking connectivity."""

    num_candidates = 8  # candidate positions sampled per sensor

    # pick sensors to attempt moving (random sample from active list)
    movers = random.sample(
        environment.active_sensor_list,
        min(num_move, len(environment.active_sensor_list))
    )

    # snapshot connectivity before any moves
    baseline_connectivity = calculate_connectivity_score(
        environment.sensor_list, environment.sensor_list[0].com_range
    )

    for sensor in movers:
        best_pos = None
        best_score = _coverage_gap_score(sensor, environment, k)

        # sample N candidate positions within d_max radius
        for _ in range(num_candidates):
            angle = random.uniform(0, 2 * math.pi)
            radius = random.uniform(0, d_max)
            candidate_x = sensor.x + radius * math.cos(angle)
            candidate_y = sensor.y + radius * math.sin(angle)

            # clamp to environment bounds
            candidate_x = max(0, min(environment.width - 1, candidate_x))
            candidate_y = max(0, min(environment.height - 1, candidate_y))

            # score candidate: how much under-covered area does it help?
            candidate_score = _coverage_gap_score_at(
                candidate_x, candidate_y, sensor.sensing_range, environment, k
            )

            # lower gap score = better; only consider if strictly better
            if candidate_score < best_score:
                # temporarily move sensor to check connectivity
                old_x, old_y = sensor.x, sensor.y
                sensor.x, sensor.y = candidate_x, candidate_y

                new_connectivity = calculate_connectivity_score(
                    environment.sensor_list, sensor.com_range
                )

                # accept only if connectivity not worsened
                if new_connectivity >= baseline_connectivity:
                    best_pos = (candidate_x, candidate_y)
                    best_score = candidate_score

                # revert for now — apply best at end
                sensor.x, sensor.y = old_x, old_y

        # apply the best valid move found
        if best_pos is not None:
            sensor.x, sensor.y = best_pos


def _coverage_gap_score(sensor, environment, k):
    """Count cells in sensor's current range that are under-covered (< k).
    Lower = better coverage in this sensor's neighborhood."""
    gap = 0
    sr = sensor.sensing_range
    for i in range(int(max(0, sensor.y - sr)), int(min(environment.height, sensor.y + sr))):
        for j in range(int(max(0, sensor.x - sr)), int(min(environment.width, sensor.x + sr))):
            if sensor.is_point_covered(j, i):
                if environment.grid[i][j] < k:
                    gap += 1
    return gap


def _coverage_gap_score_at(cx, cy, sensing_range, environment, k):
    """Count cells that would be under-covered (< k) in the neighborhood
    of a hypothetical sensor at (cx, cy). Lower = better."""
    gap = 0
    for i in range(int(max(0, cy - sensing_range)), int(min(environment.height, cy + sensing_range))):
        for j in range(int(max(0, cx - sensing_range)), int(min(environment.width, cx + sensing_range))):
            dist = math.sqrt((cx - j)**2 + (cy - i)**2)
            if dist <= sensing_range:
                if environment.grid[i][j] < k:
                    gap += 1
    return gap


# caclulates fitness of scenarios after 
def calculate_fitness(sensors, environment, k):
    global total_covered_points
    global total_kcovered_points

    connectivity_score = calculate_connectivity_score(sensors, sensors[0].com_range)
    k_coverage_rate = total_covered_points / (environment.height * environment.width * k)

    inactivity = (len(sensors) - environment.active_sensor_count) / len(sensors)

    # mobility cost: average displacement normalized by max possible (diagonal)
    max_displacement = math.sqrt(environment.width**2 + environment.height**2)
    total_disp = sum(s.displacement() for s in sensors if s.active)
    avg_displacement = total_disp / max(1, environment.active_sensor_count)
    mobility_cost = avg_displacement / max_displacement  # 0 to 1

    if connectivity_score == 1.0:
        connectivity_score *= 100
    if k_coverage_rate == 1.0:
        k_coverage_rate *= 100

    fitness_score = (
        connectivity_score * 0.47 +
        k_coverage_rate * 0.52 +
        inactivity * 1 -
        mobility_cost * 0.3  # penalize movement, lower weight than inactivity
    )

    #print(connectivity_score, k_coverage_rate, environment.active_sensor_count, fitness_score)
    return fitness_score


def main(k, num_sensors, sensing_range, com_range, scenario_dimensions, d_max=5.0):
    global total_covered_points
    global total_kcovered_points

    sensor_positions = []
    initalized_fitness = 0

    while initalized_fitness < 99:
        initialized_environment = Environment(scenario_dimensions[0], scenario_dimensions[1])
        sensor_positions = []
        total_covered_points = 0
        total_kcovered_points = 0

        for _ in range(num_sensors):
            x = random.randint(0, initialized_environment.width)
            y = random.randint(0, initialized_environment.height)

            if (x,y) in sensor_positions:
                while (x,y) in sensor_positions:
                    x = random.randint(0, initialized_environment.width)
                    y = random.randint(0, initialized_environment.height)
                sensor_positions.append((x,y))
                new_sensor = Sensor(x, y, sensing_range, com_range)
                initialized_environment.add_sensor(new_sensor, k)
                initialized_environment.sensor_list.append(new_sensor)

            else:
                sensor_positions.append((x,y))
                new_sensor = Sensor(x, y, sensing_range, com_range)
                initialized_environment.add_sensor(new_sensor, k)
                initialized_environment.sensor_list.append(new_sensor)

        initalized_fitness = calculate_fitness(initialized_environment.sensor_list, initialized_environment, k)
    
    return eval_genomes(initialized_environment, k, d_max).active_sensor_count


#gama comparison
test1_2 = "+".join(str(main(2, 100, 10, 20, (50, 50))) for _ in range(10))
test1_3 = "+".join(str(main(3, 100, 10, 20, (50, 50))) for _ in range(10))
test1_4 = "+".join(str(main(4, 100, 10, 20, (50, 50))) for _ in range(10))

test2_2 = "+".join(str(main(2, 300, 15, 30, (100, 100))) for _ in range(10))
test2_3 = "+".join(str(main(3, 300, 15, 30, (100, 100))) for _ in range(10))
test2_4 = "+".join(str(main(4, 300, 15, 30, (100, 100))) for _ in range(10))

test3_2 = "+".join(str(main(2, 500, 20, 40, (150, 150))) for _ in range(10))
test3_3 = "+".join(str(main(3, 500, 20, 40, (150, 150))) for _ in range(10))
test3_4 = "+".join(str(main(4, 500, 20, 40, (150, 150))) for _ in range(10))

test4_20 = "+".join(str(main(3, 300, 20, 40, (100, 100))) for _ in range(10))
test4_30 = "+".join(str(main(3, 300, 30, 60, (100, 100))) for _ in range(10))
test4_40 = "+".join(str(main(3, 300, 40, 80, (100, 100))) for _ in range(10))
test4_50 = "+".join(str(main(3, 300, 50, 100, (100, 100))) for _ in range(10))
test4_60 = "+".join(str(main(3, 300, 60, 120, (100, 100))) for _ in range(10))

# com range
test5_1 = "+".join(str(main(1, 300, 15, 10, (100, 100))) for _ in range(10))
test5_2 = "+".join(str(main(1, 300, 15, 15, (100, 100))) for _ in range(10))
test5_3 = "+".join(str(main(1, 300, 15, 20, (100, 100))) for _ in range(10))
test5_4 = "+".join(str(main(1, 300, 15, 25, (100, 100))) for _ in range(10))
test5_5 = "+".join(str(main(1, 300, 15, 30, (100, 100))) for _ in range(10))

test6_2 = "+".join(str(main(2, 300, 15, 10, (100, 100))) for _ in range(10))
test6_3 = "+".join(str(main(2, 300, 15, 15, (100, 100))) for _ in range(10))
test6_4 = "+".join(str(main(2, 300, 15, 20, (100, 100))) for _ in range(10))
test6_5 = "+".join(str(main(2, 300, 15, 25, (100, 100))) for _ in range(10))
test6_6 = "+".join(str(main(2, 300, 15, 30, (100, 100))) for _ in range(10))

test7_2 = "+".join(str(main(3, 300, 15, 10, (100, 100))) for _ in range(10))
test7_3 = "+".join(str(main(3, 300, 15, 15, (100, 100))) for _ in range(10))
test7_4 = "+".join(str(main(3, 300, 15, 20, (100, 100))) for _ in range(10))
test7_5 = "+".join(str(main(3, 300, 15, 25, (100, 100))) for _ in range(10))
test7_6 = "+".join(str(main(3, 300, 15, 30, (100, 100))) for _ in range(10))

test8_2 = "+".join(str(main(4, 300, 15, 10, (100, 100))) for _ in range(10))
test8_3 = "+".join(str(main(4, 300, 15, 15, (100, 100))) for _ in range(10))
test8_4 = "+".join(str(main(4, 300, 15, 20, (100, 100))) for _ in range(10))
test8_5 = "+".join(str(main(4, 300, 15, 25, (100, 100))) for _ in range(10))
test8_6 = "+".join(str(main(4, 300, 15, 30, (100, 100))) for _ in range(10))

test9_2 = "+".join(str(main(5, 300, 15, 10, (100, 100))) for _ in range(10))
test9_3 = "+".join(str(main(5, 300, 15, 15, (100, 100))) for _ in range(10))
test9_4 = "+".join(str(main(5, 300, 15, 20, (100, 100))) for _ in range(10))
test9_5 = "+".join(str(main(5, 300, 15, 25, (100, 100))) for _ in range(10))
test9_6 = "+".join(str(main(5, 300, 15, 30, (100, 100))) for _ in range(10))


print(f"test1_2:{test1_2}")
print(f"test1_3:{test1_3}")
print(f"test1_4:{test1_4}")

print(f"test2_2:{test2_2}")
print(f"test2_3:{test2_3}")
print(f"test2_4:{test2_4}")

print(f"test3_2:{test3_2}")
print(f"test3_3:{test3_3}")
print(f"test3_4:{test3_4}")

print(f"test4_20:{test4_20}")
print(f"test4_30:{test4_30}")
print(f"test4_40:{test4_40}")
print(f"test4_50:{test4_50}")
print(f"test4_60:{test4_60}")

print(f"test5_1: {test5_1}")
print(f"test5_2: {test5_2}")
print(f"test5_3: {test5_3}")
print(f"test5_4: {test5_4}")
print(f"test5_5: {test5_5}")

print(f"test6_2: {test6_2}")
print(f"test6_3: {test6_3}")
print(f"test6_4: {test6_4}")
print(f"test6_5: {test6_5}")
print(f"test6_1: {test6_6}")

print(f"test7_2: {test7_2}")
print(f"test7_3: {test7_3}")
print(f"test7_4: {test7_4}")
print(f"test7_5: {test7_5}")
print(f"test7_1: {test7_6}")

print(f"test8_2: {test8_2}")
print(f"test8_3: {test8_3}")
print(f"test8_4: {test8_4}")
print(f"test8_5: {test8_5}")
print(f"test8_1: {test8_6}")

print(f"test9_2: {test9_2}")
print(f"test9_3: {test9_3}")
print(f"test9_4: {test9_4}")
print(f"test9_5: {test9_5}")
print(f"test9_1: {test9_6}")