import tkinter as tk
import math
import ast
import operator as op

class SafeEvaluator(ast.NodeVisitor):
    ALLOWED_OPERATORS = {
        ast.Add: op.add,
        ast.Sub: op.sub,
        ast.Mult: op.mul,
        ast.Div: op.truediv,
        ast.Pow: op.pow,
        ast.Mod: op.mod,
        ast.USub: op.neg,
        ast.UAdd: op.pos
    }

    def __init__(self, names):
        self.names = names

    def visit(self, node):
        if isinstance(node, ast.Expression):
            return self.visit(node.body)
        return super().visit(node)

    def visit_BinOp(self, node):
        left = self.visit(node.left)
        right = self.visit(node.right)
        oper = type(node.op)
        if oper in self.ALLOWED_OPERATORS:
            return self.ALLOWED_OPERATORS[oper](left, right)
        raise ValueError(f"Operator {oper} not allowed")

    def visit_UnaryOp(self, node):
        operand = self.visit(node.operand)
        oper = type(node.op)
        if oper in self.ALLOWED_OPERATORS:
            return self.ALLOWED_OPERATORS[oper](operand)
        raise ValueError(f"Unary operator {oper} not allowed")

    def visit_Constant(self, node):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numbers allowed")

    def visit_Call(self, node):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only simple function calls allowed")
        func_name = node.func.id
        if func_name not in self.names or not callable(self.names[func_name]):
            raise ValueError(f"Function '{func_name}' not allowed")
        args = [self.visit(arg) for arg in node.args]
        return self.names[func_name](*args)

    def visit_Name(self, node):
        if node.id in self.names:
            val = self.names[node.id]
            if callable(val):
                raise ValueError(f"Function '{node.id}' must be called")
            return val
        raise ValueError(f"Unknown identifier '{node.id}'")

    def generic_visit(self, node):
        raise ValueError(f"Invalid expression element: {type(node).__name__}")


def safe_eval(expr, names):
    parsed = ast.parse(expr, mode='eval')
    evaluator = SafeEvaluator(names)
    return evaluator.visit(parsed)


# ---------------- CALCULATOR ----------------
class ScientificCalculator:
    def __init__(self, root):
        self.root = root
        self.root.title("Scientific Calculator")
        self.root.geometry("520x560+200+100")
        self.root.config(bg="#1e1e1e")

        self.equation = tk.StringVar()
        self.last_result = None
        self.angle_in_degrees = tk.BooleanVar(value=True)
        self.history = []
        self.history_window = None

        self.display = tk.Entry(
            root, textvariable=self.equation, font=("Arial", 22, 'bold'),
            bd=10, width=30, bg="#000000", fg="#00FF00", relief="ridge", justify="right"
        )
        self.display.grid(row=0, column=0, columnspan=8, pady=15, padx=10, sticky="nsew")

        # DEG / RAD toggle
        self.mode_button = tk.Checkbutton(
            root, text="Deg", variable=self.angle_in_degrees, bg="#1e1e1e", fg="white",
            font=("Arial", 10), command=self._update_mode_label
        )
        self.mode_button.grid(row=1, column=0, sticky="w", padx=8)

        self.mode_label = tk.Label(root, text="(Degrees)", bg="#1e1e1e", fg="#cccccc")
        self.mode_label.grid(row=1, column=1, sticky="w")

        # HISTORY button aligned to right
        self.history_button = tk.Button(
            root, text="History", bg="#1e1e1e", fg="white",
            font=("Arial", 10), activebackground="#333333",
            command=self.toggle_history_window
        )
        self.history_button.grid(row=1, column=7, sticky="e", padx=8)

        self.root.bind("<Return>", self._on_enter_press)
        self.root.bind("<BackSpace>", self._on_backspace)

        for i in range(10):
            root.grid_rowconfigure(i, weight=1)
        for j in range(8):
            root.grid_columnconfigure(j, weight=1)

        self.create_buttons()

    def _update_mode_label(self):
        self.mode_label.config(text="(Degrees)" if self.angle_in_degrees.get() else "(Radians)")

    def create_buttons(self):
        sci_buttons = [
            ("sin", 2, 0), ("cos", 2, 1), ("tan", 2, 2),
            ("asin", 2, 3), ("acos", 2, 4), ("atan", 2, 5),
            ("pi", 4, 5), ("C", 6, 5),

            ("ln", 3, 0), ("log", 3, 1), ("sqrt", 3, 2),
            ("^", 3, 3), ("EXP", 3, 4), ("ANS", 3, 5),
            ("ANS+", 5, 5), ("AC", 7, 5),
        ]

        for txt, r, c in sci_buttons:
            self.make_button(txt, r, c, "#333333", "white")

        buttons = [
            ('7', 4, 0), ('8', 4, 1), ('9', 4, 2), ('/', 4, 3),
            ('(', 4, 4), 

            ('4', 5, 0), ('5', 5, 1), ('6', 5, 2), ('-', 5, 3),
            (')', 5, 4), 

            ('1', 6, 0), ('2', 6, 1), ('3', 6, 2), ('+', 6, 3),
            ('%', 6, 4), 

            ('+/-', 7, 0), ('0', 7, 1), ('.', 7, 2), ('*', 7, 3), ('=', 7, 4)
        ]

        for txt, r, c in buttons:
            self.make_button(txt, r, c, "#444444", "#00FFAA")

    def make_button(self, txt, r, c, bg, fg):
        btn = tk.Button(
            self.root, text=txt, bg=bg, fg=fg,
            font=("Arial", 14), activebackground="#666666",
            command=lambda t=txt: self.on_button_click(t)
        )
        btn.grid(row=r, column=c, sticky="nsew", padx=2, pady=2)

    def _on_enter_press(self, event):
        self.on_button_click("=")

    def _on_backspace(self, event):
        eq = self.equation.get()
        self.equation.set(eq[:-1])

    def _build_safe_names(self):
        deg = self.angle_in_degrees.get()

        def wrap_trig(func, inv=False):
            if not inv:
                return (lambda x: func(math.radians(x))) if deg else func
            else:
                return (lambda x: math.degrees(func(x))) if deg else func

        names = {
            "pi": math.pi,
            "e": math.e,
            "sin": wrap_trig(math.sin),
            "cos": wrap_trig(math.cos),
            "tan": wrap_trig(math.tan),
            "asin": wrap_trig(math.asin, True),
            "acos": wrap_trig(math.acos, True),
            "atan": wrap_trig(math.atan, True),
            "sqrt": math.sqrt,
            "log": lambda x: math.log10(x),
            "ln": lambda x: math.log(x),
            "pow": pow,
        }

        names["ANS"] = self.last_result if self.last_result is not None else 0
        return names

    def evaluate_expression(self, expr):
        expr = expr.replace("^", "**").strip()
        if not expr:
            return ""
        return safe_eval(expr, self._build_safe_names())

    def toggle_history_window(self):
        if self.history_window and tk.Toplevel.winfo_exists(self.history_window):
            self.history_window.destroy()
            self.history_window = None
            return

        win = tk.Toplevel(self.root)
        win.title("History")
        win.geometry("+740+100")
        win.config(bg="#1e1e1e")

        frame = tk.Frame(win, bg="#1e1e1e")
        frame.pack(fill="both", expand=True)

        scrollbar = tk.Scrollbar(frame)
        listbox = tk.Listbox(frame, yscrollcommand=scrollbar.set,
                              font=("Arial", 12), bg="#111", fg="white")
        scrollbar.config(command=listbox.yview)
        scrollbar.pack(side="right", fill="y")
        listbox.pack(side="left", fill="both", expand=True)

        for item in self.history:
            listbox.insert(tk.END, item)

        listbox.bind("<Double-1>", lambda e: self.insert_from_history(listbox))

        self.history_window = win
        win.listbox = listbox

    def insert_from_history(self, listbox):
        sel = listbox.curselection()
        if sel:
            expr = listbox.get(sel[0]).split("=")[0].strip()
            self.equation.set(expr)

    def record_history(self, expr, result):
        entry = f"{expr} = {result}"
        self.history.insert(0, entry)
        if len(self.history) > 100:
            self.history.pop()

    def on_button_click(self, char):
        eq = self.equation.get()

        if char == "AC":
            self.equation.set("")
            return

        if char == "C":
            self.equation.set(eq[:-1])
            return

        if char == "=":
            try:
                val = self.evaluate_expression(eq)
                if isinstance(val, float) and val.is_integer():
                    val = int(val)
                self.last_result = val
                self.record_history(eq, val)
                self.equation.set(str(val))
            except:
                self.equation.set("Error")
            return

        if char == "+/-":
            try:
                val = -self.evaluate_expression(eq)
                if isinstance(val, float) and val.is_integer():
                    val = int(val)
                self.equation.set(str(val))
            except:
                self.equation.set("Error")
            return

        if char == "%":
            try:
                val = self.evaluate_expression(eq) / 100
                if isinstance(val, float) and val.is_integer():
                    val = int(val)
                self.equation.set(str(val))
            except:
                self.equation.set("Error")
            return

        if char == "EXP":
            self.equation.set(eq + "e")
            return

        if char == "pi":
            self.equation.set(eq + "pi")
            return

        if char in ("sin","cos","tan","asin","acos","atan","sqrt","log","ln"):
            try:
                val = self.evaluate_expression(eq)
                res = self._build_safe_names()[char](val)
                if isinstance(res, float) and res.is_integer():
                    res = int(res)
                self.record_history(f"{char}({eq})", res)
                self.equation.set(str(res))
                self.last_result = res
            except:
                self.equation.set("Error")
            return

        if char == "ANS":
            if self.last_result is not None:
                self.equation.set(eq + str(self.last_result))
            return

        if char == "ANS+":
            if self.last_result is not None:
                self.equation.set(eq + "+" + str(self.last_result))
            return

        self.equation.set(eq + char)


if __name__ == "__main__":
    root = tk.Tk()
    app = ScientificCalculator(root)
    root.mainloop()