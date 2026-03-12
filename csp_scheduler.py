from constraint import Problem

def solve_csp(workload_data):
    problem = Problem()
    if not workload_data: return None

    for item in workload_data:
        # val = (emp, room, day, time, workload_idx, assignment_idx)
        problem.addVariable(item['id'], item['PossibleAssignments'])

    def no_conflict(v1, v2):
        # If at the same day and same time
        if v1[2] == v2[2] and v1[3] == v2[3]:
            # Cannot have same teacher OR same room
            return v1[0] != v2[0] and v1[1] != v2[1]
        return True

    vars = [item['id'] for item in workload_data]
    for i in range(len(vars)):
        for j in range(i + 1, len(vars)):
            problem.addConstraint(no_conflict, (vars[i], vars[j]))

    # Use a faster solver search
    return problem.getSolution()