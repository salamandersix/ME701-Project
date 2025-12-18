import sys
import threading
import numpy as np
import math

from PyQt5.QtWidgets import (QWidget, QPushButton, QGridLayout, QLineEdit, QLabel, QApplication, QTextEdit)
from PyQt5.QtCore import pyqtSignal, QObject
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

class SolverSignals(QObject):
    update_plot = pyqtSignal(np.ndarray, np.ndarray, np.ndarray)  # u, v, p
    update_info = pyqtSignal(str)

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

class NavierStokes(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("2D Navier-Stokes Solver")
        self.setFixedSize(1600, 600) 

        grid = QGridLayout()
        self.setLayout(grid)
        
#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
        self.presets = {
             #Preset 1
            "Couette Flow": {
            "NX": "40",
            "NY": "40",
            "LX": "1.0",
            "LY": "1.0",
            "Iterations": "10000",
            "Poisson_Iterations": "200",
            "Kinematic_Viscosity": "0.01",
            "Density": "1.0",
            "dt": "0.0001",
            "bc_top": False,   # True = Neumann, False = Dirichlet
            "bc_bottom": False,
            "bc_left": True,
            "bc_right": True,
            "vbc_top": False,
            "vbc_bottom": False,
            "vbc_left": False,
            "vbc_right": False,
            "U_top": "1.0",
            "V_top": "0.0",
            "U_bottom": "-1.0",
            "V_bottom": "0.0",
            "U_left": "0.0",
            "V_left": "0.0",
            "U_right": "0.0",
            "V_right": "0.0",
             },
             #Preset 2
            "Developing Flow in Pipe": {
            "NX": "40",
            "NY": "40",
            "LX": "3.0",
            "LY": "1.0",
            "Iterations": "30000",
            "Poisson_Iterations": "100",
            "Kinematic_Viscosity": "0.01",
            "Density": "1.0",
            "dt": "0.0001",
            "bc_top": True,
            "bc_bottom": True,
            "bc_left": True,
            "bc_right": False,
            "vbc_top": False,
            "vbc_bottom": False,
            "vbc_left": False,
            "vbc_right": True,
            "U_top": "0.0",
            "V_top": "0.0",
            "U_bottom": "0.0",
            "V_bottom": "0.0",
            "U_left": "1.0",
            "V_left": "0.0",
            "U_right": "0.0",
            "V_right": "0.0",
            },
            #Preset 3
            "Cool Vortices": {
            "NX": "60",
            "NY": "60",
            "LX": "1.0",
            "LY": "1.0",
            "Iterations": "10000",
            "Poisson_Iterations": "250",
            "Kinematic_Viscosity": "0.01",
            "Density": "1.0",
            "dt": "0.0001",
            "bc_top": False,   
            "bc_bottom": False,
            "bc_left": False,
            "bc_right": False,
            "vbc_top": False,
            "vbc_bottom": False,
            "vbc_left": False,
            "vbc_right": False,
            "U_top": "1.0",
            "V_top": "0.0",
            "U_bottom": "-1.0",
            "V_bottom": "0.0",
            "U_left": "0.0",
            "V_left": "-1.0",
            "U_right": "0.0",
            "V_right": "1.0",
            }
        }

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        "Column 1: Text Inputs"

        self.NX = QLineEdit("75")
        self.NY = QLineEdit("75")
        self.LX = QLineEdit("1.0")
        self.LY = QLineEdit("1.0")
        self.Iterations = QLineEdit("5000")
        self.Poisson_Iterations = QLineEdit("100")
        self.Kinematic_Viscosity = QLineEdit("0.01")
        self.Density = QLineEdit("1.0")
        self.dt = QLineEdit("0.0001")
        
        labels = ["# Nodes (X Direction)", "# Nodes (Y Direction)", "X Wall Length", "Y Wall Length", "# Navier-Stokes Iterations", "# Poisson-Correction Iterations", "Kinematic Viscosity", "Density", "Time step (dt)"]

        edits = [self.NX, self.NY, self.LX, self.LY, self.Iterations, self.Poisson_Iterations, self.Kinematic_Viscosity, self.Density, self.dt]

        for i, (lbl, edit) in enumerate(zip(labels, edits)):
            grid.addWidget(QLabel(lbl + ":"), i, 1)
            grid.addWidget(edit, i, 2)

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
        "Column 0: Tutorials"

        help_buttons = []
        for i in range(len(labels)):
            btn = QPushButton("?")
            btn.setFixedWidth(25)
            help_buttons.append(btn)

            grid.addWidget(btn, i, 0)
            btn.clicked.connect(lambda _, idx=i: self.print_help(idx))
        
        "Row 1 Tutorials"
        ""
        for j in range(4):
            btn = QPushButton("?")
            btn.setFixedWidth(25)
            help_buttons.append(btn)

            grid.addWidget(btn, 0, j+4)

            btn.clicked.connect(lambda _, idx=j+9: self.print_help(idx))

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------        

        "Presets"
        preset_row = len(labels) + 1
        for i, name in enumerate(self.presets.keys()):
            btn = QPushButton(name)
            grid.addWidget(btn, preset_row, i+3, 1, 1)  
            btn.clicked.connect(lambda _, n=name: self.load_preset(n))
        
        "Oscillate Button"
        self.oscillate_btn = QPushButton("Oscillate Top Wall?")
        for btn in [self.oscillate_btn]:
             btn.setCheckable(True)

        def toggle_oscillate(): self.oscillate_btn.setText("Oscillating Every x dt:" if self.oscillate_btn.isChecked() else "Oscillate Top Wall?")
        self.oscillate_btn.clicked.connect(toggle_oscillate)
        grid.addWidget(self.oscillate_btn, 10,6)

        self.Oscillate_every = QLineEdit("5000")
        grid.addWidget(self.Oscillate_every, 10, 7)

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        #Simulate Button
        simulate_btn = QPushButton("Simulate")
        simulate_btn.clicked.connect(self.start_solver_thread)
        grid.addWidget(simulate_btn, len(labels), 0, 1, 3)

        # Cancel Button
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.stop_solver)
        grid.addWidget(cancel_btn, len(labels)+1, 0, 1, 3)

 #------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        "Column 2: Pressure Boundary Conditions"

        wall_labels = ["Top Wall", "Bottom Wall", "Left Wall", "Right Wall"]
        for i, lbl in enumerate(wall_labels, start=1):
            grid.addWidget(QLabel(lbl + ":"), i+1, 3)

        self.bc_top_btn = QPushButton("Neumann")
        self.bc_bottom_btn = QPushButton("Dirichlet (0)")
        self.bc_left_btn = QPushButton("Dirichlet (0)")
        self.bc_right_btn = QPushButton("Dirichlet (0)")

        #Make toggleable
        for btn in [self.bc_top_btn, self.bc_bottom_btn, self.bc_left_btn, self.bc_right_btn]:
            btn.setCheckable(True)

        self.bc_top_btn.setChecked(True)

        #Functions to toggle text
        def toggle_top(): self.bc_top_btn.setText("Neumann" if self.bc_top_btn.isChecked() else "Dirichlet (0)")
        def toggle_bottom(): self.bc_bottom_btn.setText("Neumann" if self.bc_bottom_btn.isChecked() else "Dirichlet (0)")
        def toggle_left(): self.bc_left_btn.setText("Neumann" if self.bc_left_btn.isChecked() else "Dirichlet (0)")
        def toggle_right(): self.bc_right_btn.setText("Neumann" if self.bc_right_btn.isChecked() else "Dirichlet (0)")

        #Connect signals
        self.bc_top_btn.clicked.connect(toggle_top)
        self.bc_bottom_btn.clicked.connect(toggle_bottom)
        self.bc_left_btn.clicked.connect(toggle_left)
        self.bc_right_btn.clicked.connect(toggle_right)

        grid.addWidget(QLabel("Pressure Boundary Conditions:"), 1, 4)
        grid.addWidget(self.bc_top_btn, 2, 4)
        grid.addWidget(self.bc_bottom_btn, 3, 4)
        grid.addWidget(self.bc_left_btn, 4, 4)
        grid.addWidget(self.bc_right_btn, 5, 4)

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        "Column 3: Velocity Boundary Conditions"

        self.vbc_top_btn = QPushButton("Dirichlet (user specified)")
        self.vbc_bottom_btn = QPushButton("Dirichlet (user specified)")
        self.vbc_left_btn = QPushButton("Dirichlet (user specified)")
        self.vbc_right_btn = QPushButton("Dirichlet (user specified)")

        #Make toggleable
        for btn in [self.vbc_top_btn, self.vbc_bottom_btn, self.vbc_left_btn, self.vbc_right_btn]:
            btn.setCheckable(True)

        #Toggle text
        def toggle_vtop(): self.vbc_top_btn.setText("Neumann" if self.vbc_top_btn.isChecked() else "Dirichlet (user specified)")
        def toggle_vbottom(): self.vbc_bottom_btn.setText("Neumann" if self.vbc_bottom_btn.isChecked() else "Dirichlet (user specified)")
        def toggle_vleft(): self.vbc_left_btn.setText("Neumann" if self.vbc_left_btn.isChecked() else "Dirichlet (user specified)")
        def toggle_vright(): self.vbc_right_btn.setText("Neumann" if self.vbc_right_btn.isChecked() else "Dirichlet (user specified)")

        self.vbc_top_btn.clicked.connect(toggle_vtop)
        self.vbc_bottom_btn.clicked.connect(toggle_vbottom)
        self.vbc_left_btn.clicked.connect(toggle_vleft)
        self.vbc_right_btn.clicked.connect(toggle_vright)

        grid.addWidget(QLabel("Velocity Boundary Conditions:"), 1, 5)
        grid.addWidget(self.vbc_top_btn, 2, 5)
        grid.addWidget(self.vbc_bottom_btn, 3, 5)
        grid.addWidget(self.vbc_left_btn, 4, 5)
        grid.addWidget(self.vbc_right_btn, 5, 5)

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        "Columns 4-5: Velocity Inputs"

        self.U_top_input = QLineEdit("1.0")
        self.V_top_input = QLineEdit("0.0")
        self.U_bottom_input = QLineEdit("0.0")
        self.V_bottom_input = QLineEdit("0.0")
        self.U_left_input = QLineEdit("0.0")
        self.V_left_input = QLineEdit("0.0")
        self.U_right_input = QLineEdit("0.0")
        self.V_right_input = QLineEdit("0.0")

        grid.addWidget(QLabel("Velocity (X Component)"), 1, 6)
        grid.addWidget(QLabel("Velocity (Y Component)"), 1, 7)
        grid.addWidget(self.U_top_input, 2, 6)
        grid.addWidget(self.V_top_input, 2, 7)
        grid.addWidget(self.U_bottom_input, 3, 6)
        grid.addWidget(self.V_bottom_input, 3, 7)
        grid.addWidget(self.U_left_input, 4, 6)
        grid.addWidget(self.V_left_input, 4, 7)
        grid.addWidget(self.U_right_input, 5, 6)
        grid.addWidget(self.V_right_input, 5, 7)

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        "Terminal Text Box"

        self.output_box = QTextEdit()
        self.output_box.setReadOnly(True)  # user cannot edit
        start_row = 6
        row_span = 4 
        grid.addWidget(self.output_box, start_row, 3, row_span, 5)  # row, col, rowspan, colspan
        self.output_box.setPlainText("Welcome to my 2D Navier-Stokes Solver.\n\nThe current parameters produce lid driven cavity flow.\n\nAdjust domain/simulation parameters on the left.\nAdjust pressure and velocity boundary conditions above.\nYou can use predefined Presets Below as examples. Choose ''Oscillating Top Wall'' to make the top wall oscillate as a sin function (Values under 1000 not supported).\n \nTo learn about a parameter, press [?]\n\nPress 'Simulate' to start.")

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        "Column 6: MatPlotLib"

        self.fig = Figure()
        self.canvas = FigureCanvas(self.fig)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_aspect('auto')
        self.ax.set_xlabel("x")
        self.ax.set_ylabel("y")

        #canvas spans rows to match input + BC toggles
        grid.addWidget(self.canvas, 0, 8, len(labels)+2, 1)
        
        # Signals
        self.signals = SolverSignals()
        self.signals.update_plot.connect(self.update_plot)
        self.signals.update_info.connect(self.print_info)

        # Store quiver and contour
        self.Q = None
        self.pressure_plot = None

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    
    "Print to Terminal Box Function"

    def print_help(self, index):
        topics = [
            "NX = number of grid nodes in X direction.\n\nIncreasing NX improves spatial resolution and accuracy, but also increases computational cost.\n\nLarger NX may require smaller dt for stability.",
            "NY = number of grid nodes in Y direction.\n\nIncreasing NY improves spatial resolution and accuracy, but also increases computational cost.\n\nLarger NY may require smaller dt for stability.",
            "LX = length of the domain in X.\n\nUse a larger LX for a wider simulation domain.",
            "LY = length of the domain in Y.\n\nUse a larger LY for a taller simulation domain.",
            "Iterations = number of iterations in the Navier-Stokes solver.\n\nMore Iterations allow the simulation to progress further in time.\n\nCombine high Iterations, high Poisson Iterations, and low dt for the most accurate simulation, but be prepared to wait forever.",
            "Poisson Iterations = number of iterations used to solve the pressure correction equation.\n\nMore Poisson Iterations can improve convergence of the pressure field.\n\nCombine high Iterations, high Poisson Iterations, and low dt for the most accurate simulation, but be prepared to wait forever.",
            "Kinematic Viscosity (nu) = property of the fluid describing its resistance to flow.\n\nHigher nu leads to more diffusion and may require larger dt for stability.",
            "Density (rho) = property of the fluid describing mass per unit volume.",
            "dt = time step through the Navier Stokes Simulation.\n\nIf dt does not satisfy the CFL condition for stability, a notification will appear and a stable dt will be calculated and used instead.\n\nSmaller dt increases stability and better enforces incompressibility, but slows down the simulation.",
            "Pressure Boundary Conditions:\n\nDirichlet: Pressure is set to zero along the wall.\n\nNeumann: Pressure gradient is specified along the wall, allowing flow-driven changes.",
            "Velocity Boundary Conditions:\n\nDirichlet: Velocity is set to a fixed value along the wall of the user's choosing.\n\nUse 0 for a no-slip wall.\nPositive Values (+): Up, Right\nNegative Values (-): Down, Left\n\nNeumann: Velocity gradient is specified along the wall, allowing the fluid to slip freely.",
            "X-Component of Velocity (u) = Fluid velocity along the wall in the x-direction.\n\nUsed with Dirichlet BCs to set wall velocity.\n\nHigh velocities with large dt can lead to instability.",
            "Y-Component of Velocity (v) = Fluid velocity along the wall in the y-direction.\n\nUsed with Dirichlet BCs to set wall velocity.\n\nHigh velocities with large dt can lead to instability."
        ]
        self.output_box.setPlainText(f"{topics[index]}")

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------  
    
    "Load Preset Function"

    def load_preset(self, preset_name):
        preset = self.presets[preset_name]
        
        # Text fields
        self.NX.setText(preset["NX"])
        self.NY.setText(preset["NY"])
        self.LX.setText(preset["LX"])
        self.LY.setText(preset["LY"])
        self.Iterations.setText(preset["Iterations"])
        self.Poisson_Iterations.setText(preset["Poisson_Iterations"])
        self.Kinematic_Viscosity.setText(preset["Kinematic_Viscosity"])
        self.Density.setText(preset["Density"])
        self.dt.setText(preset["dt"])
        
        self.U_top_input.setText(preset["U_top"])
        self.V_top_input.setText(preset["V_top"])
        self.U_bottom_input.setText(preset["U_bottom"])
        self.V_bottom_input.setText(preset["V_bottom"])
        self.U_left_input.setText(preset["U_left"])
        self.V_left_input.setText(preset["V_left"])
        self.U_right_input.setText(preset["U_right"])
        self.V_right_input.setText(preset["V_right"])
        
        # Boundary condition buttons
        self.bc_top_btn.setChecked(preset["bc_top"])
        self.bc_bottom_btn.setChecked(preset["bc_bottom"])
        self.bc_left_btn.setChecked(preset["bc_left"])
        self.bc_right_btn.setChecked(preset["bc_right"])
        self.vbc_top_btn.setChecked(preset["vbc_top"])
        self.vbc_bottom_btn.setChecked(preset["vbc_bottom"])
        self.vbc_left_btn.setChecked(preset["vbc_left"])
        self.vbc_right_btn.setChecked(preset["vbc_right"])
        
        # Update button text to reflect the check state
        self.bc_top_btn.setText("Neumann" if self.bc_top_btn.isChecked() else "Dirichlet (0)")
        self.bc_bottom_btn.setText("Neumann" if self.bc_bottom_btn.isChecked() else "Dirichlet (0)")
        self.bc_left_btn.setText("Neumann" if self.bc_left_btn.isChecked() else "Dirichlet (0)")
        self.bc_right_btn.setText("Neumann" if self.bc_right_btn.isChecked() else "Dirichlet (0)")
        
        self.vbc_top_btn.setText("Neumann" if self.vbc_top_btn.isChecked() else "Dirichlet (user specified)")
        self.vbc_bottom_btn.setText("Neumann" if self.vbc_bottom_btn.isChecked() else "Dirichlet (user specified)")
        self.vbc_left_btn.setText("Neumann" if self.vbc_left_btn.isChecked() else "Dirichlet (user specified)")
        self.vbc_right_btn.setText("Neumann" if self.vbc_right_btn.isChecked() else "Dirichlet (user specified)")

        self.print_info(f"Loaded {preset_name}.")

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

    "Start Solver in Thread Function"

    def start_solver_thread(self):
        if getattr(self, 'solver_thread', None) and self.solver_thread.is_alive():
            self.print_info("Solver already running!")
            return
        self.running = True
        self.solver_thread = threading.Thread(target=self.run_solver)
        self.solver_thread.start()

    "Stop Solver Function"

    def stop_solver(self):
        self.running = False
        self.print_info("Simulation cancelled.")

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

    "The Solver in Question"

    def run_solver(self):
        try:
            "Number of points per axis"
            NX = int(self.NX.text())
            NY = int(self.NY.text())

            "Length of axes"
            LX = float(self.LX.text())
            LY = float(self.LY.text())

            "Iterations of main loop and iterations of poisson loop"
            Iterations = int(self.Iterations.text())
            Poisson_Iterations = int(self.Poisson_Iterations.text())

            "Fluid Properties"
            nu = float(self.Kinematic_Viscosity.text())
            rho = float(self.Density.text())

            "Time Step"
            dt_user = float(self.dt.text())

        except ValueError:
            self.signals.update_info.emit("Error: Invalid input numbers.")
            return

        "Plotting"
        plot_every = max(1, Iterations // 50)

        "Grid"
        x = np.linspace(0, LX, NX)
        y = np.linspace(0, LY, NY)

        "Space between points"
        dx = x[1] - x[0]
        dy = y[1] - y[0]
        X, Y = np.meshgrid(x, y)

        "Velocity and pressure arrays"
        u_prev = np.zeros_like(X)
        v_prev = np.zeros_like(X)
        p_prev = np.zeros_like(X)

        "Boundary Conditions"
        U_top = float(self.U_top_input.text())
        V_top = float(self.V_top_input.text())
        U_bottom = float(self.U_bottom_input.text())
        V_bottom = float(self.V_bottom_input.text())
        U_left = float(self.U_left_input.text())
        V_left = float(self.V_left_input.text())
        U_right = float(self.U_right_input.text())
        V_right = float(self.V_right_input.text())

        #Determine velocity BC type from button
        v_bc_top = "Neumann" if self.vbc_top_btn.isChecked() else "Dirichlet"
        v_bc_bottom = "Neumann" if self.vbc_bottom_btn.isChecked() else "Dirichlet"
        v_bc_left = "Neumann" if self.vbc_left_btn.isChecked() else "Dirichlet"
        v_bc_right = "Neumann" if self.vbc_right_btn.isChecked() else "Dirichlet"

        #Determine pressure BC type from button
        p_bc_top = "Neumann" if self.bc_top_btn.isChecked() else "Dirichlet"
        p_bc_bottom = "Neumann" if self.bc_bottom_btn.isChecked() else "Dirichlet"
        p_bc_left = "Neumann" if self.bc_left_btn.isChecked() else "Dirichlet"
        p_bc_right = "Neumann" if self.bc_right_btn.isChecked() else "Dirichlet"

        #Determine if top wall is oscillating
        if self.oscillate_btn.isChecked():
             Oscillate_every = float(self.Oscillate_every.text())
             if Oscillate_every < 1000:
                Oscillate_every = 5000
                self.Oscillate_every.setText("5000")
             Oscillate_boolean = True
        else:
            Oscillate_every = float(self.Oscillate_every.text())
            if Oscillate_every < 1000:
                Oscillate_every = 5000
                self.Oscillate_every.setText("5000")
            Oscillate_boolean = False

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        "Helper Functions"

        #central difference df/dx = [f(xi+1) - f(xi-1)] / 2dx
        def central_difference_x(f):
            diff = np.zeros_like(f)
            diff[1:-1, 1:-1] = (f[1:-1, 2:] - f[1:-1, 0:-2]) / (2 * dx)
            return diff

        def central_difference_y(f):
            diff = np.zeros_like(f)
            diff[1:-1, 1:-1] = (f[2:, 1:-1] - f[0:-2, 1:-1]) / (2 * dy)
            return diff
        
        #laplace ∇^2f = d2x/dx2 + d2f/dy2 = (f[i,j-1] - 2f[i,j] +f[i,j+1])/dx2 + (f[i-1,j] -2[fi,j] +f[i+1,j])/dy2
        #Example:
        #center f[i,j] = f[1:-1 , 1:-1]
        #above f[i-1,j] = f[0:-2 , 1:-1]
        #left f[i,j-1] = f[1:-1 , 0:-2]

        def laplace(f):
            diff = np.zeros_like(f)
            diff[1:-1, 1:-1] = ((f[1:-1, 0:-2] - 2*f[1:-1, 1:-1] + f[1:-1, 2:]) / dx**2 + (f[0:-2, 1:-1] - 2*f[1:-1, 1:-1] + f[2:, 1:-1]) / dy**2)
            return diff
        
        def divergence(u, v, p, tstep):
            dudx = central_difference_x(u)
            dvdy = central_difference_y(v)
            div = dudx + dvdy
            div_interior = div[1:-1, 1:-1]
            
            max_div = np.max(np.abs(div_interior))
            rms_div = np.sqrt(np.mean(div_interior**2))
            
            # Pressure info
            p_max = np.max(p)
            p_min = np.min(p)

            Remax = abs(max(U_top*LX/nu, U_bottom*LX/nu, V_left*LY/nu, V_right*LY/nu, V_top*LY/nu, V_bottom*LY/nu, U_left*LX/nu, U_right*LX/nu))

            check = CFL_condition(u, v, dx, dy, nu)
            if check < dt_user:
                 self.signals.update_info.emit(f"Step {tstep}:\n\nPressure max={p_max:.3e}\nPressure min={p_min:.3e}\n\nMax divergence={max_div:.3e}\nRMS divergence={rms_div:.3e}\nMax Reynolds Number={Remax:.3e}\n\nWarning: CFL Condition Violated. Using dt={check:.3e} instead! (Enter smaller dt next time)")
            else:
                 self.signals.update_info.emit(f"Step {tstep}:\n\n Pressure max={p_max:.3e}\nPressure min={p_min:.3e}\n\nMax divergence={max_div:.3e}\nRMS divergence={rms_div:.3e}\nMax Reynolds Number={Remax:.3e}")
            
        def CFL_condition(u_prev,v_prev,dx,dy,nu):
            u_max = np.max(np.abs(u_prev))
            v_max = np.max(np.abs(v_prev))
            dt_adv = min(dx / (u_max + 1e-10), dy / (v_max + 1e-10))  #avoid division by zero
            dt_diff = 0.25 * min(dx**2, dy**2) / nu
            dt_cfl = 0.5 * min(dt_adv, dt_diff)  #0.5 is a safety factor
            if dt_cfl < dt_user:
                 return dt_cfl
            else:
                 return dt_user

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

        "Time-stepping loop"

        for tstep in range(Iterations):
            dudx = central_difference_x(u_prev)
            dudy = central_difference_y(u_prev)
            dvdx = central_difference_x(v_prev)
            dvdy = central_difference_y(v_prev)
            lap_u = laplace(u_prev)
            lap_v = laplace(v_prev)

            dt = CFL_condition(u_prev,v_prev,dx,dy,nu)

            #Solve momentum without Pressure Gradient
            #du/dt + udu/dx + vdu/dy = nu∇^2 u
            #du/dt = -udu/dx - vdu/dy + nu∇^2 u
            #(u_star - u_prev)/dt = -udu/dx - vdu/dy + nu∇^2 u
            #u_star = u_prev - dt(udu/dx + vdu/dy) + dt*nu∇^2 u

            u_star = u_prev - dt * (u_prev * dudx + v_prev * dudy) + dt * nu * lap_u
            v_star = v_prev - dt * (u_prev * dvdx + v_prev * dvdy) + dt * nu * lap_v

            if v_bc_top == "Dirichlet" and Oscillate_boolean == False:
                    u_star[-1, :] = U_top
                    v_star[-1, :] = V_top
                      
            elif v_bc_top == "Neumann":
                    u_star[-1, :] = u_star[-2, :] 
                    v_star[-1, :] = v_star[-2, :] 

            elif v_bc_top == "Dirichlet" and Oscillate_boolean == True:
                    u_star[-1, :] = U_top*math.sin(2*math.pi * tstep / Oscillate_every)
                    v_star[-1, :] = V_top                 

            if v_bc_bottom == "Dirichlet":
                    u_star[0, :] = U_bottom
                    v_star[0, :] = V_bottom
                      
            elif v_bc_bottom == "Neumann":
                    u_star[0, :] = u_star[1, :] 
                    v_star[0, :] = v_star[1, :] 

            if v_bc_left == "Dirichlet":
                    u_star[:, 0] = U_left
                    v_star[:, 0] = V_left
                      
            elif v_bc_left == "Neumann":
                    u_star[:, 0] = u_star[:, 1] 
                    v_star[:, 0] = v_star[:, 1] 

            if v_bc_right == "Dirichlet":
                    u_star[:, -1] = U_right
                    v_star[:, -1] = V_right
                      
            elif v_bc_right == "Neumann":
                    u_star[:, -1] = u_star[:, -2] 
                    v_star[:, -1] = v_star[:, -2] 

            dudx_star = central_difference_x(u_star)
            dvdy_star = central_difference_y(v_star)

            "Pressure Poisson Correction"
            #Momentum equation WITH pressure gradient
            
            #(u_next - u_prev)/dt = -u_prev du/dx - v_prev du/dy + nu∇^2 u_prev - (1/Density)∇p_next
            #u_next = u_prev - dt(udu/dx + vdu/dy) + dt*nu∇^2 u - dt*(1/Density)∇p_next

            #SUBSTITUTE: 
            #u_star = u_prev - dt(udu/dx + vdu/dy) + dt*nu∇^2 u

            #u_next = u_star - dt*(1/Density)∇p_next

            #ENFORCE INCOMPRESSIBILITY
            #∇⋅u_next = 0
            #∇⋅u_next = ∇⋅u_star - dt*(1/Density)∇⋅∇p_next = 0
            #∇^2 p_next = (Density/dt)∇⋅u_star
            #∇^2 p_next = (Density/dt)(dudx_star + dvdy_star)

            RHS = (rho/dt) * (dudx_star + dvdy_star)

            #LHS = Laplace p_next
            #∇^2 p_next = d2p/dx2 + d2p/dy2 = (p[i,j-1] - 2p[i,j] +p[i,j+1])/dx2 + (p[i-1,]j -2p[i,j] +p[i+1,j])/dy2 = RHS[i,j]

            #SOLVE FOR p[i,j]
            #-2(1/dx2 + 1/dy2)p[i,j] + (p[i-1,j] + p[i+1,j])/dx2 + (p[i,j-1] + p[i,j+1])/dy2 = RHS[i,j]
            #p[i,j] = (dy2(p[i,j-1] + p[i,j+1]) + dx2(p[i-1,j] + p[i+1,j]) - dx2*dy2*RHS[i,j]) / (2(dx2 + dy2))

            p_next = np.zeros_like(p_prev)
            for _ in range(Poisson_Iterations):
                p_next[1:-1, 1:-1] = ((dy**2 * (p_next[1:-1, 0:-2] + p_next[1:-1, 2:]) +  dx**2 * (p_next[0:-2, 1:-1] + p_next[2:, 1:-1]) - dx**2 * dy**2 * RHS[1:-1, 1:-1]) / (2*(dx**2 + dy**2)))
             
                "Boundary conditions"

                #Neumann: dp/dn = 0
                #No pressure gradient perpendicular to wall = Impermeable walls

                #Dirichlet: p = 0
                #Directly set pressure on wall (necessary for unique solution)

                if p_bc_top == "Dirichlet":
                    p_next[-1, :] = 0  
                elif p_bc_top == "Neumann":
                    p_next[-1, :] = p_next[-2, :]  

                if p_bc_bottom == "Dirichlet":
                    p_next[0, :] = 0  
                elif p_bc_bottom == "Neumann":
                    p_next[0, :] = p_next[1 , :]  

                if p_bc_left == "Dirichlet":
                    p_next[: , 0] = 0  
                elif p_bc_left == "Neumann":
                    p_next[: , 0] = p_next[: , 1]  

                if p_bc_right == "Dirichlet":
                    p_next[: , -1] = 0  
                elif p_bc_right == "Neumann":
                    p_next[: , -1] = p_next[: , -2]  

            dpdx = central_difference_x(p_next)
            dpdy = central_difference_y(p_next)

            "Velocity Corrections for Incompressible Flow"
            #u_next = u_star - dt*(1/Density)∇p_next

            #Components:
            #u_next = u_star - dt*(1/Density)dp/dx_next
            #v_next = v_star - dt*(1/Density)dp/dy_next

            u_next = u_star - dt / rho * dpdx
            v_next = v_star - dt / rho * dpdy

            if v_bc_top == "Dirichlet" and Oscillate_boolean == False:
                    u_next[-1, :] = U_top
                    v_next[-1, :] = V_top
                      
            elif v_bc_top == "Neumann":
                    u_next[-1, :] = u_star[-2, :] 
                    v_next[-1, :] = v_star[-2, :] 

            elif v_bc_top == "Dirichlet" and Oscillate_boolean == True:
                    u_next[-1, :] = U_top*math.sin(2*math.pi * tstep / Oscillate_every)
                    v_next[-1, :] = V_top                 

            if v_bc_bottom == "Dirichlet":
                    u_next[0, :] = U_bottom
                    v_next[0, :] = V_bottom
                      
            elif v_bc_bottom == "Neumann":
                    u_next[0, :] = u_star[1, :] 
                    v_next[0, :] = v_star[1, :] 

            if v_bc_left == "Dirichlet":
                    u_next[:, 0] = U_left
                    v_next[:, 0] = V_left
                      
            elif v_bc_left == "Neumann":
                    u_next[:, 0] = u_star[:, 1] 
                    v_next[:, 0] = v_star[:, 1] 

            if v_bc_right == "Dirichlet":
                    u_next[:, -1] = U_right
                    v_next[:, -1] = V_right
                      
            elif v_bc_right == "Neumann":
                    u_next[:, -1] = u_star[:, -2] 
                    v_next[:, -1] = v_star[:, -2] 

            #Advance in time
            u_prev, v_prev, p_prev = u_next, v_next, p_next

            if not self.running:
                break  #stop the simulation

            #Update plot
            if Oscillate_boolean == False:
                if tstep % plot_every == 0:
                    self.signals.update_plot.emit(u_prev.copy(), v_prev.copy(), p_prev.copy())
                    
                    divergence(u_next, v_next, p_next, tstep)
            else:
                 if tstep % 100 == 0:
                    self.signals.update_plot.emit(u_prev.copy(), v_prev.copy(), p_prev.copy())
                    
                    divergence(u_next, v_next, p_next, tstep)
                 

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

    "Update Plot"

    def update_plot(self, u, v, p):
        self.ax.clear()
        self.ax.set_aspect('equal')
        self.ax.set_xlabel("x")
        self.ax.set_ylabel("y")
        self.ax.set_title("Velocity Field")
        NX, NY = u.shape[1], u.shape[0]
        LX = float(self.LX.text())
        LY = float(self.LY.text())
        x = np.linspace(0, LX, NX)
        y = np.linspace(0, LY, NY)
        X, Y = np.meshgrid(x, y)

        #Pressure contour
        self.ax.contourf(X, Y, p, levels=100, cmap='coolwarm', alpha=0.7)

        #Velocity quiver
        magnitude = np.sqrt(u**2 + v**2)
        self.ax.quiver(X, Y, u, v, magnitude, cmap="jet", scale=5, pivot="mid")

        self.canvas.draw()

    #print info
    def print_info(self, info_str):
        self.output_box.setPlainText(info_str)  #overwrite previous text

#------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = NavierStokes()
    win.show()
    sys.exit(app.exec_())
