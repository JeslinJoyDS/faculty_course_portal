
// ========================================
// API Configuration
// ========================================

// Use Flask directly during local development.
// Use the same-origin API after Docker deployment.

const isLocalDevelopment =
    ["localhost", "127.0.0.1"].includes(window.location.hostname)
    && window.location.port === "8080";

const API_BASE_URL = isLocalDevelopment
    ? "http://127.0.0.1:5000/api"
    : "/api";


// ========================================
// Application Data
// ========================================

let courses = [];
let assignments = [];
let resources = [];


// ========================================
// API Request Function
// ========================================

async function fetchData(endpoint) {

    const response = await fetch(
        `${API_BASE_URL}/${endpoint}`,
        {
            cache: "no-store",
            signal: AbortSignal.timeout(5000)
        }
    );

    if (!response.ok) {
        throw new Error(
            `API request failed: ${response.status}`
        );
    }

    return await response.json();

}


// ========================================
// Page Navigation
// ========================================

const navButtons = document.querySelectorAll(".nav-btn");
const pages = document.querySelectorAll(".page");

const pageTitles = {
    dashboard: "Faculty Dashboard",
    courses: "My Courses",
    assignments: "Assignments",
    resources: "Learning Resources",
    health: "System Health"
};

navButtons.forEach(button => {

    button.addEventListener("click", () => {

        const selectedPage = button.dataset.page;

        navButtons.forEach(btn => {
            btn.classList.remove("active");
        });

        pages.forEach(page => {
            page.classList.remove("active-page");
        });

        button.classList.add("active");

        document
            .getElementById(selectedPage)
            .classList.add("active-page");

        document.getElementById("page-title").textContent =
            pageTitles[selectedPage];

        if (selectedPage === "health") {
            checkBackendHealth();
        }

    });

});


// ========================================
// Display Courses
// ========================================

function displayCourses(courseData, containerId) {

    const container = document.getElementById(containerId);

    container.replaceChildren();

    if (courseData.length === 0) {
        container.textContent = "No courses found.";
        return;
    }

    courseData.forEach(course => {

        const card = document.createElement("article");
        card.className = "course-card";

        const code = document.createElement("span");
        code.className = "course-code";
        code.textContent = course.code;

        const name = document.createElement("h3");
        name.textContent = course.name;

        const description = document.createElement("p");
        description.textContent = course.description;

        card.append(code, name, description);

        container.appendChild(card);

    });

}


// ========================================
// Display Assignments and Resources
// ========================================

function displayItems(items, containerId) {

    const container = document.getElementById(containerId);

    container.replaceChildren();

    if (items.length === 0) {
        container.textContent = "No items available.";
        return;
    }

    items.forEach(item => {

        const card = document.createElement("article");
        card.className = "item-card";

        const course = document.createElement("span");
        course.className = "course-code";
        course.textContent = item.course;

        const title = document.createElement("h3");
        title.textContent = item.title;

        const description = document.createElement("p");
        description.textContent = item.description;

        card.append(course, title, description);

        container.appendChild(card);

    });

}


// ========================================
// Dashboard Statistics
// ========================================

function updateDashboard(stats) {

    document.getElementById("course-count").textContent =
        stats.courses;

    document.getElementById("assignment-count").textContent =
        stats.assignments;

    document.getElementById("resource-count").textContent =
        stats.resources;

}


// ========================================
// Course Search
// ========================================

document
    .getElementById("course-search")
    .addEventListener("input", function () {

        const searchText = this.value.toLowerCase();

        const filteredCourses = courses.filter(course =>
            course.name.toLowerCase().includes(searchText) ||
            course.code.toLowerCase().includes(searchText) ||
            course.description.toLowerCase().includes(searchText)
        );

        displayCourses(filteredCourses, "course-list");

    });


// ========================================
// Backend Health Check
// ========================================

async function checkBackendHealth() {

    const status = document.getElementById("backend-status");
    const message = document.getElementById("health-message");

    status.textContent = "Checking...";
    status.className = "status pending";

    message.textContent = "";

    try {

        const data = await fetchData("health");

        if (data.status !== "healthy") {
            throw new Error("Backend is unhealthy");
        }

        status.textContent = "Running";
        status.className = "status online";

        message.textContent =
            `Backend API is responding successfully. ` +
            `Version: ${data.version} | ` +
            `Environment: ${data.environment}`;

    } catch (error) {

        status.textContent = "Not connected";
        status.className = "status offline";

        message.textContent =
            "Backend API is unavailable. Please check the backend server.";

        console.error("Health check error:", error);

    }

}

document
    .getElementById("health-check")
    .addEventListener("click", checkBackendHealth);


// ========================================
// Initialize Application
// ========================================

async function initializeApp() {

    const containerIds = [
        "dashboard-courses",
        "course-list",
        "assignment-list",
        "resource-list"
    ];

    containerIds.forEach(id => {
        document.getElementById(id).textContent =
            "Loading data from backend...";
    });

    try {

        // Retrieve data from all APIs

        const results = await Promise.all([
            fetchData("courses"),
            fetchData("assignments"),
            fetchData("resources"),
            fetchData("stats")
        ]);

        courses = results[0];
        assignments = results[1];
        resources = results[2];

        const stats = results[3];

        // Update dashboard

        updateDashboard(stats);

        // Display courses

        displayCourses(courses, "dashboard-courses");
        displayCourses(courses, "course-list");

        // Display assignments and resources

        displayItems(assignments, "assignment-list");
        displayItems(resources, "resource-list");

        console.log("Backend data loaded successfully.");

    } catch (error) {

        console.error("Application loading error:", error);

        updateDashboard({
            courses: "--",
            assignments: "--",
            resources: "--"
        });

        containerIds.forEach(id => {

            document.getElementById(id).textContent =
                "Unable to load data. Start the backend server and refresh the page.";

        });

    }

    await checkBackendHealth();

}


// ========================================
// Start Application
// ========================================

initializeApp();
