# project/ga_optimizer.py

import random
from deap import base, creator, tools, algorithms

def evaluate_schedule(individual):
    """
    Fitness function to evaluate a schedule. A lower score is better.
    It calculates penalties for conflicts and rewards for desirable properties.
    """
    conflicts = 0
    teacher_schedule = {}

    # Create a set to quickly check for duplicate time slots
    # The format is: (teacher, time) and (room, time)
    occupied_slots = set()

    for assignment in individual:
        subject, (teacher, room, time) = assignment

        # Teacher Conflict Check
        teacher_slot = (teacher, time)
        if teacher_slot in occupied_slots:
            conflicts += 10  # High penalty for a hard conflict
        occupied_slots.add(teacher_slot)

        # Room Conflict Check
        room_slot = (room, time)
        if room_slot in occupied_slots:
            conflicts += 10  # High penalty for a hard conflict
        occupied_slots.add(room_slot)
        
        # Group times by teacher to calculate schedule spread
        if teacher not in teacher_schedule:
            teacher_schedule[teacher] = []
        teacher_schedule[teacher].append(time)

    # Optimization Goal: Minimize the number of days a teacher must be on campus
    # This is a "soft constraint" or preference.
    teacher_days_penalty = 0
    for teacher, times in teacher_schedule.items():
        days = set(time_slot.split('-')[0] for time_slot in times)
        teacher_days_penalty += len(days)

    # The final fitness is the sum of hard conflicts and soft penalties.
    # We want to minimize this value.
    return conflicts + teacher_days_penalty,


def run_ga_optimization(csp_solutions):
    """
    Optimizes a set of initial schedules using a Genetic Algorithm.
    """
    if not csp_solutions:
        print("GA Optimizer: No CSP solutions provided to optimize.")
        return None

    # --- DEAP Setup ---
    # We are minimizing a single objective (the fitness score)
    creator.create("FitnessMin", base.Fitness, weights=(-1.0,))
    # An "Individual" is a schedule, which is represented as a list, with the FitnessMin property
    creator.create("Individual", list, fitness=creator.FitnessMin)
    toolbox = base.Toolbox()

    # The csp_solutions are dicts, but the GA works better with lists of items
    flat_solutions = [list(sol.items()) for sol in csp_solutions]

    # --- Register DEAP Toolbox Operators ---

    # CORRECTED REGISTRATION:
    # 1. First, create a helper function that returns one random schedule.
    toolbox.register("get_random_schedule", random.choice, flat_solutions)
    # 2. Then, use that helper to create an individual. `initIterate` takes the container
    #    (Individual) and the function that provides the contents (get_random_schedule).
    toolbox.register("individual", tools.initIterate, creator.Individual, toolbox.get_random_schedule)

    # The rest of the operators remain the same
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)
    toolbox.register("evaluate", evaluate_schedule)
    toolbox.register("mate", tools.cxTwoPoint) # Crossover
    toolbox.register("mutate", tools.mutShuffleIndexes, indpb=0.1) # Mutation
    toolbox.register("select", tools.selTournament, tournsize=3) # Selection

    # --- Run the Genetic Algorithm ---
    pop_size = 50
    num_generations = 40
    pop = toolbox.population(n=pop_size)

    print(f"\n--- GA Optimizer ---")
    print(f"Running GA with {pop_size} individuals for {num_generations} generations...")
    
    # Run the evolution
    algorithms.eaSimple(pop, toolbox, cxpb=0.7, mutpb=0.2, ngen=num_generations, verbose=False)

    # Select the single best individual from the final population
    best_individual = tools.selBest(pop, 1)[0]
    
    print("\nBest schedule found by GA:")
    return best_individual

if __name__ == '__main__':
    # This part allows testing the GA script directly
    from csp_scheduler import generate_csp_schedules
    initial_schedules = generate_csp_schedules()
    
    if initial_schedules:
        optimized_schedule = run_ga_optimization(initial_schedules)
        if optimized_schedule:
            for assignment in optimized_schedule:
                subject = assignment[0]
                teacher, room, time = assignment[1]
                day, start, end = time.split('-')
                print(f"  - Subject: {subject}, Teacher: {teacher}, Room: {room}, Day: {day}, Time: {start}:00-{end}:00")
            print(f"Fitness Score (lower is better): {optimized_schedule.fitness.values[0]}")