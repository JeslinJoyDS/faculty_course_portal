Faculty Internship Program
DevOps Project Submission Guidelines
1. Project Requirements
Each participant must submit a working application consisting of:
• Frontend: User interface of the application.
• Backend: Server-side application that handles API requests.
Database is not required. Participants can use sample data, static data or in-memory data within
the backend.
2. Expected Project Structure
Organise your project with separate frontend and backend folders.
project-name/
|
|-- frontend/
|   |-- Dockerfile
|   `-- source files
|
|-- backend/
|   |-- Dockerfile
|   `-- source files
|
`-- .github/
    `-- workflows/
        `-- ci-cd.yml
The folder structure can vary depending on the technology used, but frontend and backend code
must be clearly separated.
3. Submission Requirements
Participants must complete the following:
1 Push the complete project source code to GitHub.
2 Ensure that both frontend and backend are included in the repository.
3 Include the Dockerfiles for frontend and backend.
4 Include the GitHub Actions workflow file (ci-cd.yml).
5 Ensure that the CI/CD pipeline builds and pushes both Docker images to GHCR.
6 Deploy the application to the EC2 instance using the configured GitHub Actions pipeline.
7 Verify that the deployed frontend and backend are working correctly.
4. What to Submit
Submit the following details:
Item
Submission
Project Name
GitHub Repository
Name of your application
Public URL of your GitHub repository
Frontend URL
Backend API URL
Deployed application URL
Deployed backend endpoint
CI/CD Status
5. Final Verification
Before submitting, ensure that:
Successful pipeline execution
Frontend application loads successfully.
Backend API responds successfully.
Frontend can communicate with the backend.
Both Docker images are available in GHCR.
GitHub Actions pipeline completes successfully.
Application is accessible through the EC2 public IP or configured domain.
No passwords, API keys, SSH keys or other sensitive credentials are committed to GitHub.
6. Important Instructions
• Database integration is not required for this assignment.
• The application must contain both frontend and backend components.
• Use sample or in-memory data wherever data storage is needed.
• Do not submit only screenshots or source code without a working deployment.
• Ensure that the GitHub repository is accessible to the evaluators.
Expected Outcome: A working frontend and backend application, hosted on AWS EC2 and
deployed through an automated GitHub Actions CI/CD pipeline.