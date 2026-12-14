# import PyPDF2
#
#
# def extract_text_from_pdf(pdf_path):
#     with open(pdf_path, "rb") as file:
#         reader = PyPDF2.PdfReader(file)
#         text = "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
#     return [line for line in text.split("\n") if any(c.isalpha() for c in line)]
#
#
# def compare_pdfs(pdf1_path, pdf2_path):
#     lines1 = extract_text_from_pdf(pdf1_path)
#     lines2 = extract_text_from_pdf(pdf2_path)
#
#     max_len = max(len(lines1), len(lines2))
#
#     for i in range(max_len):
#         line1 = lines1[i] if i < len(lines1) else ""
#         line2 = lines2[i] if i < len(lines2) else ""
#
#         if line1.strip() != line2.strip():
#             print(f"Line {i + 1}:\nPDF1: {line1}\nPDF2: {line2}\n")


import pypdf


def extract_text_from_pdf(pdf_path):
    with open(pdf_path, "rb") as file:
        reader = pypdf.PdfReader(file)
        text = "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
    return [line for line in text.split("\n") if any(c.isalpha() for c in line)]


def compare_pdfs(pdf1_path, pdf2_path):
    lines1 = extract_text_from_pdf(pdf1_path)
    lines2 = extract_text_from_pdf(pdf2_path)

    max_len = max(len(lines1), len(lines2))

    for i in range(max_len):
        line1 = lines1[i] if i < len(lines1) else ""
        line2 = lines2[i] if i < len(lines2) else ""

        if line1.strip() != line2.strip():
            print(f"Line {i + 1}:\nPDF1: {line1}\nPDF2: {line2}\n")


if __name__ == "__main__":
    pdf1_path = "C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/too_lazy_to_program_accurate_name_generation_cant_expect_everything_from_kwnstantina_like_i_did_go_select_names_on_your_own.pdf"
    pdf2_path = "C:/Users/james/PycharmProjects/hedging/Futures_Statistics/Services/KServices/netor_trad_combination_default.pdf"

    compare_pdfs(pdf1_path, pdf2_path)
