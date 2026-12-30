
from app.services.image_generation_service import (
    generate_concise_image_prompt,
)


def test_gemini_prompt_generation():

    print("\nTesting Gemini Dynamic Prompt Generator...\n")

    prompt = generate_concise_image_prompt(
        project_description=(
            "A modern website for a premium coffee brand "
            "selling speciality coffee online."
        ),
        design_preferences=(
            "Minimal design, warm earthy colours, "
            "elegant typography, clean product layout, "
            "premium visual appearance."
        ),
        domain="Web",
    )

    word_count = len(prompt.split())

    print("Generated Prompt:\n")
    print(prompt)

    print("\nPrompt Word Count:", word_count)

    assert 200 <= word_count <= 500, (
        "Prompt length is outside the required range."
    )

    print("\nSUCCESS: Gemini prompt generation passed!")


if __name__ == "__main__":
    test_gemini_prompt_generation()
