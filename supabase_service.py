from supabase import create_client
from dotenv import load_dotenv
import os

load_dotenv()

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY")
)

def get_questions():
    result = (
        supabase
        .table("leetcode")
        .select("*")
        .order("parent_topic")
        .execute()
    )

    return result.data


def save_solution(
        question_id,
        heading,
        priority_order,
        language,
        solution,
        time_complexity,
        space_complexity
):
    return (
        supabase
        .table("leet_solution")
        .insert({
            "question_id": question_id,
            "heading": heading,
            "language": language,
            "solution": solution,
            "priority_order": priority_order,
            "time_complexity": time_complexity,
            "space_complexity": space_complexity
        })
        .execute()
    )


def delete_solutions(question_id):
    return (
        supabase
        .table("leet_solution")
        .delete()
        .eq("question_id", question_id)
        .execute()
    )