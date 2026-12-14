> **Nguồn:** `Chapter 3 Project.docx` (đề bài của giảng viên), chuyển sang Markdown ngày 14/12/2026 để agent đọc được.
> Giữ nguyên nội dung gốc (tiếng Anh); hình ở `img/`. Bản đặc tả nhóm chốt: [`SPEC-base-pin.md`](SPEC-base-pin.md).

**COURSE PROJECT**

# Intelligent Warehouse Robot Management System

*Path planning and task scheduling using AI search algorithms*

### Business scenario and problem statement

Suppose a logistics company operates a warehouse where goods are stored on shelves and must be collected for customer orders. Instead of sending employees to retrieve every item, the company uses mobile robots. Each robot starts at a central depot, travels to a specified pickup location, collects the goods and returns to the depot. Shelves block some routes, and narrow or congested aisles take longer to cross than ordinary aisles.

At the beginning of a planning period, the warehouse manager receives a list of pickup tasks and the available robots and work slots. Some orders must be completed early, some tasks must follow others, and certain goods can only be handled by a particular robot. A robot can perform at most one task in each slot. The manager needs to know whether every task can be completed under these conditions.

The company asks your team to develop a Python simulator that automatically finds efficient routes, calculates round-trip travel times, and uses these times to assign each task to an eligible robot and time slot. The system must report when no valid schedule exists, distinguishing proven infeasibility from a timeout. The manager must be able to change the map, tasks or robot availability and recalculate the plan. The required product is a working simulation, not a physical robot.

![Figure 1](img/figure-1.png)

*Figure 1. Expected product: illustrative interface with computed example routes and a feasible timetable. This is a design mockup, not a required interface layout or an existing software product.*

### Expected learning outcomes

- Translate a practical problem into a state-space search problem and a CSP.
- Implement the core algorithms and integrate their outputs into one working system.
- Compare algorithms experimentally and explain their strengths and limitations.

## Module 1 — Robot Path Planning

Given a two-dimensional warehouse map, find a route from the depot to a specified pickup location. Robots move one cell at a time, horizontally or vertically; obstacles cannot be entered. A normal cell takes one minute to enter and a slow cell takes five minutes. The starting cell has zero initial cost. All pickup and depot cells cost one minute to enter.

### Input and output

| **Input** | **Required output** |
|---|---|
| Grid map; start and goal coordinates; movement costs. | Route or “no path”; number of moves; total travel time; expanded nodes; runtime. |

### Required implementation

Implement BFS, DFS, UCS, Greedy Best-First Search and A*. Students must derive states, legal actions, successors, goal test, path cost and an appropriate heuristic from the grid. Do not hard-code a graph or specific routes. For A*, Manhattan distance multiplied by the minimum cost per move is an appropriate starting heuristic.

![Figure 2](img/figure-2.png)

*Figure 2. Worked example on the same map: BFS minimizes moves; A* minimizes travel time. Gray cells are obstacles, amber cells cost 5 minutes, and all other traversable cells cost 1 minute.*

In this example, BFS reaches A in 4 moves with a cost of 12 minutes. A* takes 8 moves at a cost of 8 minutes. These are one-way routes; scheduling uses the cost of both the outward and return trips.

### Acceptance tests

The program must accept multiple maps and correctly handle start = goal, unreachable destinations and weighted terrain. With positive costs and the specified heuristic, UCS and A* should return the same optimal route cost (not necessarily the same route).

## Module 2 — Robot Task Scheduling

Given the robots, pickup tasks and time slots, determine which robot will execute each task and in which slot. Each task represents a round trip from the depot to the pickup location and back.

### Example input

Two robots, R1 and R2, are available in all three slots. Both can perform every task except C, which requires R2.

| **Slot** | **Duration** |
|---|---|
| 1 | 16 min |
| 2 | 12 min |
| 3 | 16 min |

| **Task** | **Pickup** | **Specific requirement** |
|---|---|---|
| A | A | Complete in Slot 1 |
| B | B | Execute in a later slot than A |
| C | C | Only Robot 2 is eligible |
| D | D | Complete by the end of Slot 2 |

### Operational constraints

- Every task must be assigned exactly once; each robot can perform at most one task per slot.
- A robot must be available and eligible for its assigned task.
- The complete round trip must fit inside the assigned slot.
- All task-specific time windows and precedence constraints must be satisfied.

### Required implementation

Formulate the problem as a finite-domain CSP. Each task is a variable, and each domain contains candidate (robot, slot) pairs. Unary constraints eliminate infeasible pairs; binary constraints enforce conflicts and precedence. Implement and compare basic Backtracking, Backtracking + MRV, and Backtracking + MRV + Forward Checking. MAC using AC-3 is optional.

### Required output

Return a feasible timetable, including the robot, slot and estimated duration of every task, or report infeasibility when complete search proves that no assignment satisfies the constraints. If a time limit is imposed, distinguish timeout from proved infeasibility.

## Integration — How the Product Works

The scheduler must use the route costs computed by the path planner. It must not assume a fixed travel time for each task or hard-code a schedule.

![Figure 3](img/figure-3.png)

*Figure 3. Required information flow between the two AI modules and the simulator.*

### Worked demonstration

| **Task** | **Outward** | **Return** | **Round trip** | **Feasible slots\*** |
|---|---|---|---|---|
| A | 8 min | 8 min | 16 min | 1 |
| B | 6 min | 6 min | 12 min | 2, 3 |
| C | 4 min | 4 min | 8 min | 1, 2, 3 |
| D | 8 min | 8 min | 16 min | 1 |

*\*Feasible slots consider duration and task-specific time restrictions (including B after A); robot eligibility and pairwise conflicts are checked by the scheduler.*

| **Robot** | **Slot 1 (16 min)** | **Slot 2 (12 min)** | **Slot 3 (16 min)** |
|---|---|---|---|
| R1 | A (16 min) | B (12 min) | Idle |
| R2 | D (16 min) | C (8 min) | Idle |

This timetable is one feasible solution. Task A and Task D must both use Slot 1 in this instance, and they are assigned to different robots. Task B follows A; Task C is assigned to Robot 2.

### Live demonstration sequence

- Load the example warehouse and compute routes for all tasks.
- Generate and display a feasible schedule; visualize each round trip in its assigned slot.
- Change Slot 1 from 16 to 15 minutes and recompute. The system must report infeasibility because Task A requires 16 minutes and is restricted to Slot 1.
- Restore Slot 1 and modify a map obstacle or robot availability; recompute from the revised input.

Scope assumption: pickup and unloading time are zero in the example; movement times are deterministic. Multi-robot collision avoidance, physical robot control and globally optimal scheduling are outside the required scope.

## Experiments, Deliverables and Assessment

### Experiment 1 — General search

Compare all five algorithms on identical maps, start/goal pairs and movement costs. Use at least three grid sizes (e.g., 10 × 10, 20 × 20 and 50 × 50), with uniform and non-uniform costs and different obstacle densities. Include unreachable cases. Use consistent expansion-count and timing conventions; exclude visualization time.

| **Algorithm** | **Path found** | **Moves** | **Cost** | **Expanded** | **Time (ms)** |
|---|---|---|---|---|---|
| BFS |  |  |  |  |  |
| DFS |  |  |  |  |  |
| UCS |  |  |  |  |  |
| Greedy |  |  |  |  |  |
| A* |  |  |  |  |  |

### Experiment 2 — CSP solving

Compare the three required scheduling methods on the same instances, including feasible and infeasible cases, with increasing numbers of tasks, robots and constraints. Use enough slots to permit some feasible instances. Report recursive calls, backtracks and runtime; do not assume that a heuristic always improves runtime.

| **Method** | **Status** | **Calls** | **Backtracks** | **Time (ms)** |
|---|---|---|---|---|
| Backtracking |  |  |  |  |
| Backtracking + MRV |  |  |  |  |
| Backtracking + MRV + FC |  |  |  |  |

### Deliverables and assessment

- Team size: 3–5 students per group
- Duration: 3 weeks.
- Submit the Python source code, reproducible test inputs, a report (formulation, pseudocode, experimental results and analysis), and a live demonstration. Libraries are permitted for visualization and data handling, but the required search and CSP algorithms must be implemented.

| **Criterion** | **Weight** |
|---|---|
| Problem formulation | 20% |
| Algorithm implementation and correctness | 30% |
| Experimental comparison | 25% |
| Analysis and discussion | 15% |
| Working demonstration and presentation | 10% |

*Reference: Russell, S. J., & Norvig, P. (2022). Artificial Intelligence: A Modern Approach (4th ed., Global Edition). Pearson. Chapters 3 and 5.*
