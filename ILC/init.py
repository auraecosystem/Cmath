# Define a symbolic variable
x = var('x')

# Define a polynomial
f = x^3 - 3*x + 2

# Differentiate
diff(f, x)

# Solve an equation
solve(f == 0, x)

# Plot the function
plot(f, (x, -3, 3))
