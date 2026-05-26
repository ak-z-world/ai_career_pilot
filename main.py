import os
import json
import yaml
import schedule
import time
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, Process
from langchain_google_genai import ChatGoogleGenerativeAI

# Load custom tools
from tools.web_tools import WebSearchTools
from tools.gmail_tool import GmailExecutionTool
from tools.file_ops import save_resume_docx, export_run_to_excel

# Initialize Environment
load_dotenv()
os.environ["GOOGLE_API_KEY"] = os.getenv("GEMINI_API_KEY")

# Load Configs
with open('config/agents.yaml', 'r') as f: agents_config = yaml.safe_load(f)
with open('config/tasks.yaml', 'r') as f: tasks_config = yaml.safe_load(f)

# Initialize LLM with streaming disabled to avoid StopIteration errors
llm = ChatGoogleGenerativeAI(model="models/gemini-2.5-flash", temperature=0.2, disable_streaming=True)

def run_pipeline():
    print("🚀 Initializing Autonomous Job Hunt Pipeline...")
    
    # 1. Define Production-Ready Agents
    scout = Agent(
        config=agents_config['scout_agent'], 
        tools=[WebSearchTools.search_jobs, WebSearchTools.scrape_job_details], 
        llm=llm,
        max_iter=5,
        verbose=True,
        handle_validation_errors=True
    )
    architect = Agent(config=agents_config['resume_architect'], llm=llm, verbose=True)
    critic = Agent(config=agents_config['hr_critic'], llm=llm, verbose=True)
    diplomat = Agent(config=agents_config['diplomat_agent'], llm=llm, verbose=True)
    dispatcher = Agent(config=agents_config['dispatcher_agent'], tools=[GmailExecutionTool.send_application_email], llm=llm, verbose=True)

    # 2. Deep-Copy & Clean Task Configurations
    with open("resume_master.txt", "r") as r_file:
        master_resume_data = r_file.read()

    scoping_config = tasks_config['scoping_task'].copy()
    scoping_config.pop('agent', None)

    tailoring_config = tasks_config['tailoring_task'].copy()
    tailoring_config.pop('agent', None)
    tailoring_config['description'] = f"{tailoring_config['description']}\n\n[USER MASTER KNOWLEDGE BASE]:\n{master_resume_data}"

    evaluation_config = tasks_config['evaluation_task'].copy()
    evaluation_config.pop('agent', None)

    outreach_config = tasks_config['outreach_drafting_task'].copy()
    outreach_config.pop('agent', None)

    # 3. Define Tasks with Rigid Context Routing
    task_scoping = Task(config=scoping_config, agent=scout)
    task_tailoring = Task(config=tailoring_config, agent=architect, context=[task_scoping])
    
    # Provide the critic with BOTH the original job description and the tailored resume
    task_evaluation = Task(config=evaluation_config, agent=critic, context=[task_scoping, task_tailoring])
    
    # Outreach drafting needs the finalized evaluation and the tailored resume output
    task_outreach = Task(config=outreach_config, agent=diplomat, context=[task_scoping, task_evaluation, task_tailoring])

    # 4. Assemble and Execute the Master Crew
    global discovery_crew  # Maintained cleanly for final extraction summary logging block
    discovery_crew = Crew(
        agents=[scout, architect, critic, diplomat],
        tasks=[task_scoping, task_tailoring, task_evaluation, task_outreach],
        process=Process.sequential,
        verbose=2
    )
    
    print("🔍 Hunting for jobs in Chennai region and tailoring portfolio...")
    phase1_result = discovery_crew.kickoff()
    
    print("📊 Executing state orchestration parsing to Excel structures...")
    accumulated_pipeline_runs = []
    
    # Access raw string responses outputted by the precise sequential tasks
    discovered_job_summary = task_scoping.output.raw_output
    tailored_resume_content = task_tailoring.output.raw_output  # TARGET: Pull text from Architect, not the Critic JSON!
    cover_letter_content = task_outreach.output.raw_output
    
    # Intelligently extract company indicators from text streams
    company_name = "Target AI Startup"
    if "Sify" in discovered_job_summary:
        company_name = "Sify Technologies"
    elif "Zoho" in discovered_job_summary:
        company_name = "Zoho Corporation"
        
    target_role = "AI Engineer & Backend Developer (Agentic AI)"
    
    # Automatically generate the tailored docx asset using our updated textual string context
    docx_path = save_resume_docx(company_name, tailored_resume_content)
    
    # Append the run record cleanly to the excel data array matrix
    accumulated_pipeline_runs.append({
        "company": company_name,
        "role": target_role,
        "link": "https://careers.sifytechnologies.com" if "Sify" in company_name else "https://careers.zoho.com",
        "status": "Manual Upload Required (Chennai)",
        "resume_path": docx_path,
        "cover_letter": cover_letter_content
    })
        
    if not accumulated_pipeline_runs:
        accumulated_pipeline_runs.append({
            "company": "No listings discovered",
            "role": "Execution Fallback",
            "link": "N/A",
            "status": "Check Search Parameters",
            "resume_path": "N/A",
            "cover_letter": "No matching regional roles found during this cycle run."
        })

    report_location = export_run_to_excel(accumulated_pipeline_runs)
    print(f"\n✨ EXECUTION SUMMARY LOGGED PERMANENTLY TO EXCEL WORKBOOK:\n👉 {report_location}")

if __name__ == "__main__":
    if not os.path.exists("resume_master.txt"):
        print("Error: resume_master.txt missing. Please populate your data.")
        exit(1)
        
    print("System armed. Running manual execution now...")
    run_pipeline()
    
    print("\n==================================================================")
    print("📊 COMPLETE AGENT PIPELINE RUN JOB DATA EXTRACTION LOG")
    print("==================================================================")
    try:
        for index, task in enumerate(discovery_crew.tasks):
            print(f"\n[+] OUTPUT FROM PHASE task_{index}:")
            print(task.output.raw_output)
    except Exception as e:
        print(f"Unable to print crew logs: {e}")
    print("\n==================================================================")