from app.agent import ask_agent
from app.pdf_manager import index_all_pdfs


print()

print("Checking for new PDFs...")

index_all_pdfs()

print("Done.")

print()
print("=" * 60)
print("      AI RESEARCH ASSISTANT")
print("=" * 60)
print("Type 'exit' to quit.\n")


while True:

    question = input("You : ")

    if question.lower() == "exit":
        print("\nAssistant : Goodbye!")
        break

    answer = ask_agent(question)

    print("\nAssistant :\n")
    print(answer)
    print("\n" + "-" * 60)