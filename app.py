import os
from nicegui import app, ui

from supabase_service import (
    get_questions,
    save_solution,
    delete_solutions
)

from gemini_service import (
    generate_solutions
)

# ==========================================
# STATIC FILES SETUP (For Toothless Mascot)
# ==========================================
current_dir = os.path.dirname(os.path.abspath(__file__))
app.add_static_files('/static', current_dir)

# ==========================================
# LOAD QUESTIONS
# ==========================================
questions = get_questions()

question_map = {
    f"{q['question_name']} ({q['parent_topic']} • {q['difficulty']})": q
    for q in questions
}

# ==========================================
# CUSTOM STYLING & FONTS
# ==========================================
ui.add_head_html("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;500;600&family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<style>
    body {
        font-family: 'Inter', sans-serif;
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #020617 100%);
        background-attachment: fixed;
        color: #f8fafc;
    }
    
    .glass-card {
        background: rgba(30, 41, 59, 0.45);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    
    .glass-card:hover {
        border-color: rgba(255, 255, 255, 0.15);
        box-shadow: 0 12px 40px 0 rgba(99, 102, 241, 0.15);
    }

    .code-editor textarea {
        font-family: 'Fira Code', monospace !important;
        font-size: 14px !important;
        line-height: 1.6 !important;
        letter-spacing: -0.025em;
        background: #0b0f19 !important;
        color: #e2e8f0 !important;
        border-radius: 8px !important;
        padding: 12px !important;
    }
    
    .gradient-btn-primary {
        background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%) !important;
        transition: all 0.2s ease;
    }
    .gradient-btn-primary:hover {
        filter: brightness(1.1);
        transform: translateY(-1px);
    }

    .gradient-btn-success {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%) !important;
        transition: all 0.2s ease;
    }
    .gradient-btn-success:hover {
        filter: brightness(1.1);
        transform: translateY(-1px);
    }

    .gradient-btn-danger {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%) !important;
        transition: all 0.2s ease;
    }
    .gradient-btn-danger:hover {
        filter: brightness(1.1);
        transform: translateY(-1px);
    }

    /* Scrollbar Styling */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    ::-webkit-scrollbar-track {
        background: rgba(15, 23, 42, 0.5);
    }
    ::-webkit-scrollbar-thumb {
        background: rgba(99, 102, 241, 0.3);
        border-radius: 4px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: rgba(99, 102, 241, 0.5);
    }
</style>
""")

# ==========================================
# STATE
# ==========================================
selected_question = None
generated_data = None

# ==========================================
# FUNCTIONS
# ==========================================

def update_question_info():
    if not question_select.value:
        difficulty_badge.set_visibility(False)
        topic_badge.set_visibility(False)
        return

    q = question_map[question_select.value]
    
    # Update badges
    topic_badge.set_text(f"📁 {q['parent_topic']}")
    topic_badge.set_visibility(True)
    
    diff = q['difficulty'].lower()
    difficulty_badge.set_text(q['difficulty'])
    difficulty_badge.set_visibility(True)
    
    if diff == 'easy':
        difficulty_badge.classes(replace='bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 px-3 py-1 rounded-full text-xs font-semibold tracking-wider uppercase')
    elif diff == 'medium':
        difficulty_badge.classes(replace='bg-amber-500/20 text-amber-300 border border-amber-500/30 px-3 py-1 rounded-full text-xs font-semibold tracking-wider uppercase')
    else: # hard
        difficulty_badge.classes(replace='bg-rose-500/20 text-rose-300 border border-rose-500/30 px-3 py-1 rounded-full text-xs font-semibold tracking-wider uppercase')


async def generate():
    global generated_data, selected_question

    if not question_select.value:
        ui.notify("Select a question first", color="warning", icon="error")
        return

    if not cpp_code.value.strip():
        ui.notify("Paste CPP solution first", color="warning", icon="code")
        return

    generate_btn.props('loading')
    generate_save_btn.props('disable')
    
    ui.notify("Generating multi-language solutions...", color="info", icon="bolt")

    selected_question = question_map[question_select.value]

    try:
        # Run in executor to keep UI responsive
        generated_data = await background_generate(cpp_code.value)

        cpp_preview.value = generated_data["C++"]
        java_preview.value = generated_data["Java"]
        c_preview.value = generated_data["C"]
        python_preview.value = generated_data["Python"]

        time_val_label.set_text(generated_data['time_complexity'])
        space_val_label.set_text(generated_data['space_complexity'])

        ui.notify("Generated successfully!", color="positive", icon="check_circle")

    except Exception as e:
        ui.notify(f"Error: {str(e)}", color="negative", icon="error")
    finally:
        generate_btn.props(remove='loading')
        generate_save_btn.props(remove='disable')


async def background_generate(code):
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, generate_solutions, code)


def save():
    if not question_select.value:
        ui.notify("Select a question first", color="warning", icon="error")
        return

    q = question_map[question_select.value]
    qid = q["id"]

    try:
        # Save each language's solution using the value currently in its respective preview textarea
        save_solution(
            question_id=qid,
            heading=heading_input.value or f"{q['question_name']} Solution",
            priority_order=int(priority_input.value or 1),
            language="C++",
            solution=cpp_preview.value,
            time_complexity=time_val_label.text or "-",
            space_complexity=space_val_label.text or "-"
        )
        save_solution(
            question_id=qid,
            heading=heading_input.value or f"{q['question_name']} Solution",
            priority_order=int(priority_input.value or 1),
            language="Java",
            solution=java_preview.value,
            time_complexity=time_val_label.text or "-",
            space_complexity=space_val_label.text or "-"
        )
        save_solution(
            question_id=qid,
            heading=heading_input.value or f"{q['question_name']} Solution",
            priority_order=int(priority_input.value or 1),
            language="C",
            solution=c_preview.value,
            time_complexity=time_val_label.text or "-",
            space_complexity=space_val_label.text or "-"
        )
        save_solution(
            question_id=qid,
            heading=heading_input.value or f"{q['question_name']} Solution",
            priority_order=int(priority_input.value or 1),
            language="Python",
            solution=python_preview.value,
            time_complexity=time_val_label.text or "-",
            space_complexity=space_val_label.text or "-"
        )

        ui.notify("Saved successfully!", color="positive", icon="cloud_done")
    except Exception as e:
        ui.notify(f"Save error: {str(e)}", color="negative", icon="error")


def delete_current_solutions():
    if not question_select.value:
        ui.notify("Please select a question first", color="warning", icon="error")
        return

    q = question_map[question_select.value]
    qid = q["id"]

    try:
        delete_solutions(qid)
        ui.notify(f"Deleted all solutions for: {q['question_name']}", color="positive", icon="delete_forever")
    except Exception as e:
        ui.notify(f"Delete error: {str(e)}", color="negative", icon="error")


async def generate_and_save():
    await generate()
    # Check if we have some code in the preview
    if cpp_preview.value.strip():
        save()


def copy_to_clipboard(text_widget):
    ui.run_javascript(f"navigator.clipboard.writeText(document.getElementById('{text_widget.id}').value)")
    ui.notify("Code copied to clipboard!", color="success", icon="content_copy")


# ==========================================
# PAGE
# ==========================================
ui.page_title("Leetcode Solution Uploader")

# Center content wrapper
with ui.column().classes('w-full items-center px-4 py-8 max-w-7xl mx-auto'):
    
    # ----------------------------
    # HEADER SECTION WITH MASCOT (Top Right)
    # ----------------------------
    with ui.row().classes('w-full items-center justify-between mb-6 gap-4'):
        with ui.column().classes('gap-1'):
            with ui.row().classes('items-center gap-3'):
                ui.icon('auto_awesome', color='indigo').classes('text-3xl')
                ui.label("Leetcode Solution Uploader").classes("text-3xl font-extrabold tracking-tight bg-gradient-to-r from-indigo-400 via-purple-400 to-pink-400 bg-clip-text text-transparent")
            ui.label("Automate C++, Java, and C conversions instantly powered by Gemini").classes("text-slate-400 text-sm")
        
        # Raw mediumass photo of Toothless there for no reason
        ui.html('<img src="/static/toothless.png" style="width: 300px; height: auto; border-radius: 8px;" />')

    # ----------------------------
    # MAIN GRID LAYOUT
    # ----------------------------
    with ui.grid(columns='1 lg:12').classes('w-full gap-6 items-stretch'):
        
        # --- LEFT COLUMN: INPUTS (lg: 7 cols) ---
        with ui.column().classes('col-span-1 lg:col-span-7 gap-6 w-full'):
            
            # Card: Question Selection
            with ui.column().classes('glass-card p-6 w-full gap-4'):
                ui.label("1. Select Question").classes("text-lg font-bold text-indigo-300 flex items-center gap-2")
                
                question_select = ui.select(
                    options=list(question_map.keys()),
                    label="Search Leetcode Question",
                    with_input=True
                ).classes('w-full').props('dark outlined color=indigo')

                question_select.on(
                    'update:model-value',
                    lambda e: update_question_info()
                )

                # Badges row
                with ui.row().classes('gap-2 items-center min-h-[32px]'):
                    difficulty_badge = ui.label('').classes('hidden')
                    topic_badge = ui.label('').classes('bg-slate-700/40 text-slate-300 border border-slate-600/30 px-3 py-1 rounded-full text-xs font-medium')
                    topic_badge.set_visibility(False)

            # Card: Metadata Details
            with ui.column().classes('glass-card p-6 w-full gap-4'):
                ui.label("2. Solution Metadata").classes("text-lg font-bold text-indigo-300")
                
                with ui.row().classes('w-full gap-4 items-center'):
                    heading_input = ui.input(
                        label="Solution Heading",
                        placeholder="e.g. Optimized HashMap Approach"
                    ).classes('grow').props('dark outlined color=indigo')

                    priority_input = ui.number(
                        label="Priority Order",
                        value=1
                    ).classes('w-28').props('dark outlined color=indigo')

            # Card: CPP Input Code
            with ui.column().classes('glass-card p-6 w-full gap-4'):
                ui.label("3. Paste C++ Solution").classes("text-lg font-bold text-indigo-300")
                
                cpp_code = ui.textarea(
                    label="C++ Code",
                    placeholder="// Paste your correct C++ solution here..."
                ).props('dark outlined rows=14').classes('w-full code-editor')

                with ui.row().classes('w-full gap-3 mt-2'):
                    generate_btn = ui.button(
                        "Generate Solutions",
                        on_click=generate
                    ).classes('gradient-btn-primary grow py-3 text-sm font-semibold rounded-xl text-white')
                    
                    generate_save_btn = ui.button(
                        "Generate & Save",
                        on_click=generate_and_save
                    ).classes('gradient-btn-success grow py-3 text-sm font-semibold rounded-xl text-white')

        # --- RIGHT COLUMN: COMPLEXITY & PREVIEWS (lg: 5 cols) ---
        with ui.column().classes('col-span-1 lg:col-span-5 gap-6 w-full'):
            
            # Card: Complexity Badges
            with ui.row().classes('w-full gap-4'):
                # Time Complexity Card
                with ui.column().classes('glass-card p-4 grow items-center justify-center text-center gap-1'):
                    ui.icon('hourglass_empty', color='amber').classes('text-2xl')
                    ui.label("Time").classes("text-xs uppercase tracking-wider text-slate-400 font-semibold")
                    time_val_label = ui.label("-").classes("text-lg font-bold text-amber-300")
                
                # Space Complexity Card
                with ui.column().classes('glass-card p-4 grow items-center justify-center text-center gap-1'):
                    ui.icon('memory', color='blue').classes('text-2xl')
                    ui.label("Space").classes("text-xs uppercase tracking-wider text-slate-400 font-semibold")
                    space_val_label = ui.label("-").classes("text-lg font-bold text-blue-300")

            # Card: Output Code Previews (Tabs)
            with ui.column().classes('glass-card p-6 w-full grow gap-4'):
                ui.label("4. Multi-Language Output").classes("text-lg font-bold text-indigo-300")
                
                with ui.tabs().classes('w-full border-b border-slate-700/50') as tabs:
                    cpp_tab = ui.tab('C++').classes('text-slate-300 hover:text-white')
                    java_tab = ui.tab('Java').classes('text-slate-300 hover:text-white')
                    c_tab = ui.tab('C').classes('text-slate-300 hover:text-white')
                    python_tab = ui.tab('Python').classes('text-slate-300 hover:text-white')

                with ui.tab_panels(tabs, value=cpp_tab).classes('w-full bg-transparent'):
                    # C++ Tab Panel
                    with ui.tab_panel(cpp_tab).classes('p-0 pt-4 gap-3'):
                        with ui.row().classes('w-full justify-between items-center mb-2'):
                            ui.label("Generated C++ Code").classes("text-xs text-slate-400 font-medium")
                            ui.button(icon="content_copy", on_click=lambda: copy_to_clipboard(cpp_preview)).props('flat round color=grey')
                        cpp_preview = ui.textarea().props('dark outlined rows=14').classes('w-full code-editor')

                    # Java Tab Panel
                    with ui.tab_panel(java_tab).classes('p-0 pt-4 gap-3'):
                        with ui.row().classes('w-full justify-between items-center mb-2'):
                            ui.label("Generated Java Code").classes("text-xs text-slate-400 font-medium")
                            ui.button(icon="content_copy", on_click=lambda: copy_to_clipboard(java_preview)).props('flat round color=grey')
                        java_preview = ui.textarea().props('dark outlined rows=14').classes('w-full code-editor')

                    # C Tab Panel
                    with ui.tab_panel(c_tab).classes('p-0 pt-4 gap-3'):
                        with ui.row().classes('w-full justify-between items-center mb-2'):
                            ui.label("Generated C Code").classes("text-xs text-slate-400 font-medium")
                            ui.button(icon="content_copy", on_click=lambda: copy_to_clipboard(c_preview)).props('flat round color=grey')
                        c_preview = ui.textarea().props('dark outlined rows=14').classes('w-full code-editor')

                    # Python Tab Panel
                    with ui.tab_panel(python_tab).classes('p-0 pt-4 gap-3'):
                        with ui.row().classes('w-full justify-between items-center mb-2'):
                            ui.label("Generated Python Code").classes("text-xs text-slate-400 font-medium")
                            ui.button(icon="content_copy", on_click=lambda: copy_to_clipboard(python_preview)).props('flat round color=grey')
                        python_preview = ui.textarea().props('dark outlined rows=14').classes('w-full code-editor')

                # Action Buttons
                with ui.row().classes('w-full gap-3 mt-2'):
                    ui.button("Save Solutions", on_click=save).classes('gradient-btn-primary grow py-3 text-sm font-semibold rounded-xl text-white')
                    ui.button("Delete Solutions", on_click=delete_current_solutions).classes('gradient-btn-danger grow py-3 text-sm font-semibold rounded-xl text-white')

# ==========================================
# RUN
# ==========================================
import os

ui.run(
    title="Leetcode Solution Uploader",
    dark=True,
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8080))
)