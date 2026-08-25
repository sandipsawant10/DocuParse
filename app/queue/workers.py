from ..db.collections.files import files_collection
from bson import ObjectId
import os
from pdf2image import convert_from_path
import base64
from openai import OpenAI

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENAI_API_KEY,
)

SYSTEM_PROMPT = """"
You are a professional resume reviewer. You will be provided with a resume in form of images. Your task is to analyze the resume and provide a strength, weakness & improvements points. 
You will rate the resume on a scale of 1-10 on the basis of the following criteria:
1. Clarity and Readability: How easy is it to read and understand the resume?
2. Structure and Oraganization: Is the information presented in a logical and organized way?
3. Relevance of Content: Does the resume highlight relevant skills and experiences for the desired role
4. Visual Appeal: Is the resume visually appealing and professional in apperance?
5. Skills and Achievements: Does the user have the necessary skills according to the job description and according to the industry standards?

Requirements:
- Provide a detailed analysis of the resume, highlighting its strengths, weakness and areas for improvement.
- Provide a rating for the resume on a scale of 1-10 base on the above criteria.
- Output should be in structured JSON format with the following keys: strengths, weaknesses, improvements, rating.
- Output should be in pointwise format for strengths, weaknesses and improvements.

Note: 
- Do not provide any personal opinions or biases in your analysis.
- Output should be concise, clear and to the point.
- Not a single word extra should be added in the output. Only provide the required information.
- If the photo is not of a resume, then ouput should be a JSON saying "This is not a resume."

"""


def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


async def process_file(id: str, file_path: str):
    await files_collection.update_one(
        {"_id": ObjectId(id)}, {"$set": {"status": "processing"}}
    )

    await files_collection.update_one(
        {"_id": ObjectId(id)}, {"$set": {"status": "converting to images"}}
    )

    # Step1: Convert the PDF - Image
    pages = convert_from_path(file_path)
    images = []

    for i, page in enumerate(pages):
        image_save_path = f"/mnt/uploads/images/{id}/image-{i}.jpg"
        os.makedirs(os.path.dirname(image_save_path), exist_ok=True)
        page.save(image_save_path, "JPEG")
        images.append(image_save_path)

    await files_collection.update_one(
        {"_id": ObjectId(id)}, {"$set": {"status": "converting to images successs"}}
    )

    images_base64 = [encode_image(img) for img in images]

    result = client.responses.create(
        model="openrouter/free",
        instructions=SYSTEM_PROMPT,
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": "Give me a rating and detailed analysis of the resume based on the above criteria.",
                    },
                    {
                        "type": "input_image",
                        "image_url": f"data:image/jpeg;base64,{images_base64[0]}",
                    },
                ],
            }
        ],
    )
    print(result.output_text)

    await files_collection.update_one(
        {"_id": ObjectId(id)},
        {"$set": {"status": "processed", "result": result.output_text}},
    )

    # queue: Email Queue - Your file is ready
