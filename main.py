import os
import yaml
from crewai import Agent, Task, Crew, Process
from langchain_google_genai import ChatGoogleGenAI
from tools.web_tools import WebSearchTools
from tools.gmail_tool import GmailExecutionTool

# Set up API Keys
os.environ["GEMINI_API_KEY"] = "YOUR_GEMINI_API_KEY"
os.environ["SERPER_API_KEY"] = "YOUR_SERPER_API_KEY"

# Load Configurations
with open('config/agents.yaml', 'r') as f:
    agents_config = yaml.safe_load(f)
with open('config/tasks.yaml', 'r') as f:
    tasks_config = yaml.safe_load(f)

# Instantiate LLM Engine
llm = ChatGoogleGenAI(model="gemini-1.5-pro", temperature=0.2)

# Build Agents
scout_agent = Agent(
    config=agents_config['scout_agent'],
    tools=[WebSearchTools.search_jobs, WebSearchTools.scrape_job_details],
    llm=llm,
    verbose=True
)

resume_architect = Agent(
    config=agents_config['resume_architect'],
    llm=llm,
    verbose=True
)

hr_critic = Agent(
    config=agents_config['hr_critic'],
    llm=llm,
    verbose=True
)

diplomat_agent = Agent(
    config=agents_config['diplomat_agent'],
    llm=llm,
    verbose=True
)

dispatcher_agent = Agent(
    config=agents_config['dispatcher_agent'],
    tools=[GmailExecutionTool.send_application_email],
    llm=llm,
    verbose=True
)

# Build Tasks
scoping_task = Task(config=tasks_config['scoping_task'], agent=scout_agent)
tailoring_task = Task(config=tasks_config['tailoring_task'], agent=resume_architect)
evaluation_task = Task(config=tasks_config['evaluation_task'], agent=hr_critic)
outreach_drafting_task = Task(config=tasks_config['outreach_drafting_task'], agent=diplomat_agent)

# Crucial Security Step: Adding explicit Human Approval before the email gets dispatched
dispatch_task = Task(
    config=tasks_config['dispatch_task'], 
    agent=dispatcher_agent,
    human_in_the_loop=True  # CrewAI halts here for your manual inspection/edit
)

# Assemble Pipeline
crew = Crew(
    agents=[scout_agent, resume_architect, hr_critic, diplomat_agent, dispatcher_agent],
    tasks=[scoping_task, tailoring_task, evaluation_task, outreach_drafting_task, dispatch_task],
    process=Process.sequential,
    verbose=2
)

if __name__ == "__main__":
    print("--- Booting Autonomous Pipeline Agent Core ---")
    # Verify master profile data exists
    if not os.path.exists("resume_master.txt"):
        with open("resume_master.txt", "w") as f:
            f.write("Replace this text with your raw master CV details, architectural project specs, and metrics.")
        print("[!] Created placeholder 'resume_master.txt'. Populate this before running execution loops.")
    else:
        result = crew.kickoff()
        print("\n\n--- Execution Output Results ---")
        print(result)