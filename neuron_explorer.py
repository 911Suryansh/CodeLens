"""
Project 1: Interactive Neuron and Activation Explorer
Neural Networks Mini Projects

A menu-driven console application that shows how inputs, weights, bias and
activation functions determine the output of a single artificial neuron.

Only Python 3 and the standard `math` module are used. All calculations
(weighted sum, activations, softmax) are implemented by hand.
"""

import math

# ---------------------------------------------------------------------------
# Core calculations (implemented from scratch)
# ---------------------------------------------------------------------------

def weighted_sum(inputs, weights, bias):
    """z = w1*x1 + w2*x2 + ... + b"""
    total = 0.0
    for x, w in zip(inputs, weights):
        total += x * w
    return total + bias


def sigmoid(z):
    """1 / (1 + e^-z), written to avoid overflow for large negative z."""
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def relu(z):
    """max(0, z)"""
    return z if z > 0 else 0.0


def leaky_relu(z, alpha=0.01):
    """z if z > 0, otherwise alpha * z"""
    return z if z > 0 else alpha * z


def tanh(z):
    """(e^z - e^-z) / (e^z + e^-z), computed via e^(-2|z|) for stability."""
    e = math.exp(-2.0 * abs(z))
    value = (1.0 - e) / (1.0 + e)
    return value if z >= 0 else -value


def softmax(scores):
    """Numerically stable softmax: subtract the maximum score first."""
    m = max(scores)
    exps = [math.exp(s - m) for s in scores]
    total = sum(exps)
    return [e / total for e in exps]


def predict_class(probs, tol=1e-9):
    """
    Predicted class = index of the largest probability.
    Tie rule: if several classes share the maximum probability (within tol),
    the SMALLEST class label is chosen. Returns (class, tied_classes).
    """
    best = max(probs)
    tied = [i for i, p in enumerate(probs) if abs(p - best) <= tol]
    return tied[0], tied


# ---------------------------------------------------------------------------
# Safe input helpers (invalid / non-numeric entries never crash the program)
# ---------------------------------------------------------------------------

def read_float(prompt):
    while True:
        text = input(prompt).strip()
        try:
            value = float(text)
            if math.isnan(value) or math.isinf(value):
                raise ValueError
            return value
        except ValueError:
            print("  Invalid entry: '%s' is not a finite number. Try again." % text)


def read_float_list(prompt, expected=None):
    """Read space/comma separated numbers; optionally require a fixed count."""
    while True:
        text = input(prompt).replace(",", " ").split()
        try:
            values = [float(t) for t in text]
            if any(math.isnan(v) or math.isinf(v) for v in values):
                raise ValueError
        except ValueError:
            print("  Invalid entry: please type numbers only, separated by spaces.")
            continue
        if expected is not None and len(values) != expected:
            print("  Please enter exactly %d numbers (you entered %d)." % (expected, len(values)))
            continue
        if expected is None and len(values) < 2:
            print("  Please enter at least two numbers.")
            continue
        return values


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def compute_all(z, alpha):
    return {
        "Sigmoid": sigmoid(z),
        "ReLU": relu(z),
        "Leaky ReLU (alpha=%g)" % alpha: leaky_relu(z, alpha),
        "Tanh": tanh(z),
    }


def print_table(inputs, weights, bias, z, results):
    print("\n  Inputs  :", inputs)
    print("  Weights :", weights)
    print("  Bias    : %g" % bias)
    print("  +" + "-" * 30 + "+" + "-" * 14 + "+")
    print("  | %-28s | %12s |" % ("Quantity", "Value"))
    print("  +" + "-" * 30 + "+" + "-" * 14 + "+")
    print("  | %-28s | %12.6f |" % ("Weighted sum z", z))
    for name, val in results.items():
        print("  | %-28s | %12.6f |" % (name, val))
    print("  +" + "-" * 30 + "+" + "-" * 14 + "+")


def print_comparison(z_old, z_new, res_old, res_new, old_bias, new_bias):
    print("\n  Bias changed from %g to %g" % (old_bias, new_bias))
    print("  +" + "-" * 30 + "+" + "-" * 14 + "+" + "-" * 14 + "+" + "-" * 8 + "+")
    print("  | %-28s | %12s | %12s | %-6s |" % ("Quantity", "Original", "Revised", "Changed"))
    print("  +" + "-" * 30 + "+" + "-" * 14 + "+" + "-" * 14 + "+" + "-" * 8 + "+")
    print("  | %-28s | %12.6f | %12.6f | %-7s|" % ("Weighted sum z", z_old, z_new,
                                                   "Yes" if z_old != z_new else "No"))
    for name in res_old:
        changed = "Yes" if abs(res_old[name] - res_new[name]) > 1e-12 else "No"
        print("  | %-28s | %12.6f | %12.6f | %-7s|" % (name, res_old[name], res_new[name], changed))
    print("  +" + "-" * 30 + "+" + "-" * 14 + "+" + "-" * 14 + "+" + "-" * 8 + "+")


def explain_bias_change(z_old, z_new, res_old, res_new, alpha):
    print("\n  Explanation:")
    print("  * Bias is added directly to the weighted sum, so z moved from %.4f to %.4f "
          "(a shift of %.4f)." % (z_old, z_new, z_new - z_old))
    if z_old == z_new:
        print("  * The bias did not change, so no output changed.")
        return
    for name in res_old:
        o, n = res_old[name], res_new[name]
        if abs(o - n) <= 1e-12:
            if name == "ReLU":
                print("  * ReLU stayed the same: z was <= 0 both times, so the output is 0 in "
                      "both cases (the neuron is 'off').")
            else:
                print("  * %s did not change." % name)
            continue
        if name == "Sigmoid":
            print("  * Sigmoid changed (%.4f -> %.4f): it is a smooth, strictly increasing "
                  "function of z, so any shift in z changes its output." % (o, n))
        elif name == "Tanh":
            print("  * Tanh changed (%.4f -> %.4f): it is also smooth and strictly increasing, "
                  "so a different z gives a different output." % (o, n))
        elif name == "ReLU":
            if z_new <= 0 < z_old:
                print("  * ReLU changed (%.4f -> %.4f): z crossed from positive to "
                      "non-positive, so ReLU cuts the output to 0." % (o, n))
            elif z_old <= 0 < z_new:
                print("  * ReLU changed (%.4f -> %.4f): z crossed from non-positive to "
                      "positive, so the neuron switches on." % (o, n))
            else:
                print("  * ReLU changed (%.4f -> %.4f): z is positive in both cases, so ReLU "
                      "simply passes z through and follows the shift." % (o, n))
        else:  # Leaky ReLU
            if z_new <= 0 < z_old:
                print("  * Leaky ReLU changed (%.4f -> %.4f): z crossed to the negative side, "
                      "where the output is alpha*z (a small negative value, not 0)." % (o, n))
            elif z_old <= 0 < z_new:
                print("  * Leaky ReLU changed (%.4f -> %.4f): z crossed to the positive side, "
                      "so z is passed through unchanged." % (o, n))
            else:
                print("  * Leaky ReLU changed (%.4f -> %.4f): z stays on the same side, so the "
                      "output moves with z (slope 1 if positive, alpha if negative)." % (o, n))


# ---------------------------------------------------------------------------
# Menu actions
# ---------------------------------------------------------------------------

def enter_neuron_data(state):
    print("\n--- Enter neuron data ---")
    while True:
        inputs = read_float_list("  Inputs  (at least 2, space separated): ")
        weights = read_float_list("  Weights (same count as inputs)       : ")
        if len(inputs) != len(weights):
            print("  Error: %d inputs but %d weights. The counts must be equal. "
                  "Please re-enter both." % (len(inputs), len(weights)))
            continue
        break
    bias = read_float("  Bias: ")
    state.update(inputs=inputs, weights=weights, bias=bias)
    print("  Neuron data saved.")


def need_data(state):
    if state["inputs"] is None:
        print("\n  No neuron data yet. Choose option 1 first.")
        return False
    return True


def calculate_and_compare(state):
    if not need_data(state):
        return
    print("\n--- Calculate and compare activations ---")
    alpha = read_float("  Leaky ReLU alpha (e.g. 0.01): ")
    state["alpha"] = alpha
    z = weighted_sum(state["inputs"], state["weights"], state["bias"])
    print_table(state["inputs"], state["weights"], state["bias"], z, compute_all(z, alpha))


def explore_bias(state):
    if not need_data(state):
        return
    print("\n--- Explore bias ---")
    new_bias = read_float("  New bias value (inputs and weights stay the same): ")
    alpha = state["alpha"]
    z_old = weighted_sum(state["inputs"], state["weights"], state["bias"])
    z_new = weighted_sum(state["inputs"], state["weights"], new_bias)
    res_old = compute_all(z_old, alpha)
    res_new = compute_all(z_new, alpha)
    print_comparison(z_old, z_new, res_old, res_new, state["bias"], new_bias)
    explain_bias_change(z_old, z_new, res_old, res_new, alpha)


def softmax_option(state):
    print("\n--- Softmax (3 classes) ---")
    scores = read_float_list("  Enter three scores (space separated): ", expected=3)
    probs = softmax(scores)
    cls, tied = predict_class(probs)
    print("\n  Scores        :", scores)
    print("  Max score subtracted for stability: %g" % max(scores))
    print("  +--------+-------------+")
    print("  | Class  | Probability |")
    print("  +--------+-------------+")
    for i, p in enumerate(probs):
        print("  | %-6d | %11.6f |" % (i, p))
    print("  +--------+-------------+")
    print("  Sum of probabilities : %.6f" % sum(probs))
    print("  Predicted class      : %d" % cls)
    if len(tied) > 1:
        print("  Tie detected between classes %s. Tie rule: the smallest class label "
              "is chosen, so class %d is predicted." % (tied, cls))
    else:
        print("  (Tie rule: if probabilities are equal, the smallest class label wins.)")


def required_demonstration(state):
    """Runs every demonstration case required by the assignment in one go."""
    print("\n" + "=" * 70)
    print("REQUIRED DEMONSTRATION")
    print("=" * 70)
    inputs, weights = [3.0, 2.0], [0.4, -0.6]

    print("\n[1] Neuron: inputs [3, 2], weights [0.4, -0.6], bias 0.5, alpha 0.01")
    z = weighted_sum(inputs, weights, 0.5)
    print_table(inputs, weights, 0.5, z, compute_all(z, 0.01))

    print("\n[2] Bias changed to -0.5 (alpha 0.01)")
    z_old, z_new = z, weighted_sum(inputs, weights, -0.5)
    r_old, r_new = compute_all(z_old, 0.01), compute_all(z_new, 0.01)
    print_comparison(z_old, z_new, r_old, r_new, 0.5, -0.5)
    explain_bias_change(z_old, z_new, r_old, r_new, 0.01)

    print("\n[3] Alpha comparison on the revised neuron (bias -0.5)")
    print("  +-------+----------------+")
    print("  | alpha | Leaky ReLU(z)  |")
    print("  +-------+----------------+")
    for a in (0.01, 0.1):
        print("  | %-5g | %14.6f |" % (a, leaky_relu(z_new, a)))
    print("  +-------+----------------+")
    print("  Same z = %.2f; the larger alpha lets a larger share of the negative value "
          "through." % z_new)
    print("  (Also on the original neuron, z = %.2f > 0: Leaky ReLU = %.2f for both alphas.)"
          % (z_old, leaky_relu(z_old, 0.01)))

    for sc in ([3.0, 1.0, 0.2], [2.0, 2.0, 2.0]):
        print("\n[4] Softmax with", sc)
        probs = softmax(sc)
        cls, tied = predict_class(probs)
        for i, p in enumerate(probs):
            print("    class %d : %.6f" % (i, p))
        print("    sum = %.6f, predicted class = %d%s" % (
            sum(probs), cls,
            "  (tie between %s -> smallest label chosen)" % tied if len(tied) > 1 else ""))

    print("\n[5] Manual verification (neuron with bias 0.5)")
    print("    z = (3)(0.4) + (2)(-0.6) + 0.5 = 1.2 - 1.2 + 0.5 = 0.5")
    print("    program z       = %.6f" % weighted_sum(inputs, weights, 0.5))
    print("    sigmoid(0.5) = 1/(1+e^-0.5) = 1/(1+0.606531) = 0.622459")
    print("    program sigmoid = %.6f" % sigmoid(0.5))


# ---------------------------------------------------------------------------
# Main menu loop
# ---------------------------------------------------------------------------

MENU = """
==================== NEURON & ACTIVATION EXPLORER ====================
  1. Enter neuron data (inputs, weights, bias)
  2. Calculate and compare activations (set Leaky ReLU alpha)
  3. Explore bias (change only the bias)
  4. Softmax for three classes
  5. Run the required demonstration
  6. Exit
======================================================================"""


def main():
    state = {"inputs": None, "weights": None, "bias": None, "alpha": 0.01}
    actions = {
        "1": enter_neuron_data,
        "2": calculate_and_compare,
        "3": explore_bias,
        "4": softmax_option,
        "5": required_demonstration,
    }
    while True:
        print(MENU)
        try:
            choice = input("Choose an option (1-6): ").strip()
        except EOFError:
            print("\nInput ended. Goodbye!")
            break
        if choice == "6":
            print("Goodbye!")
            break
        if choice in actions:
            actions[choice](state)
        else:
            print("\n  Invalid choice '%s'. Please type a number from 1 to 6." % choice)


if __name__ == "__main__":
    main()
