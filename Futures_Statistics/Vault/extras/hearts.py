import sys
def print_hearts(word, length):
    import random

    x_coefficients = [0.03, 0.04, 0.05]  # Coefficients for x
    y_coefficients = [0.05]  # Coefficients for y

    x_coefficient = random.choice(x_coefficients)
    y_coefficient = random.choice(y_coefficients)

    heart = '\n'.join([''.join([(word[(x - y) % len(word)] if ((x * x_coefficient) ** 2 + (y * y_coefficient) ** 2 - 1) ** 3 - (
                x * x_coefficient) ** 2 * (y * y_coefficient) ** 3 <= 0 else ' ') for x in range(-length, length)]) for y in
                       range(length, -length, -1)])

    print(heart)  # Strip leading and trailing whitespace
    print()  # Print one empty line after each heart


# Example usage
sentence = "eloris eisai kai g ta paidia to jereis fadazomai ayto pou thelw na pw me ayto to mini programma einai eyxaristw pou me anexesai kai kinda mou eleipsses kinda poly ligo kinda ligo kinda ligo poly kinda poly kinda poly poly kinda poly poly poly poly <3"
words=sentence.split(' ')
original_stdout = sys.stdout
with open('hearts.txt', 'w', encoding='utf-8') as file:
    sys.stdout = file  # Change the standard output to the file we created.
    for word in words:
        print_hearts(word, 100)
    sys.stdout = original_stdout  # Reset the standard output to its original value

print("Hearts have been written to hearts_output.txt")
# for word in words:
#     print_hearts(word, 100)
