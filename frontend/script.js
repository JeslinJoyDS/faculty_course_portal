// ========================================
// API Configuration
// ========================================

// In Docker / on EC2, Nginx serves this page and forwards /api/* to the
// Flask backend, so the browser only uses relative paths (no IP addresses).
// The only exception is the optional local development mode where the page
// is served by "python -m http.server 8080" and Flask runs on port 5000.

const isLocalDevelopment =
    ["localhost", "127.0.0.1"].includes(window.location.hostname)
    && window.location.port === "8080";

const API_BASE_URL = isLocalDevelopment
    ? "http://127.0.0.1:5000/api"
    : "/api";

const REQUEST_TIMEOUT_MS = 8000;
const HEALTH_REFRESH_MS = 30000;


// ========================================
// Application Data (loaded from the backend)
// ========================================

const state = {
    courses: [],
    assignments: [],
    resources: [],
    resourceFilter: "",
    today: null,        // "YYYY-MM-DD" in the backend's application timezone
    timezone: null
};


// ========================================
// API Request Function
// ========================================

class ApiRequestError extends Error {
    constructor(message, status = 0, details = null) {
        super(message);
        this.status = status;
        this.details = details;
    }
}

// Sends a request to the backend and returns { data, ms }.
// "ms" is the measured round-trip time in milliseconds.
async function apiRequest(endpoint, { method = "GET", body } = {}) {

    const options = {
        method,
        cache: "no-store",
        headers: {},
        signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS)
    };

    if (body !== undefined) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(body);
    }

    const started = performance.now();
    let response;

    try {
        response = await fetch(`${API_BASE_URL}/${endpoint}`, options);
    } catch (error) {
        const reason = error.name === "TimeoutError"
            ? "The backend did not respond in time."
            : "Cannot reach the backend API.";
        throw new ApiRequestError(reason);
    }

    const ms = performance.now() - started;

    let data = null;
    try {
        data = await response.json();
    } catch {
        // Non-JSON response (for example an Nginx 502 page).
    }

    if (!response.ok) {
        const message = (data && data.error)
            || `Request failed with HTTP status ${response.status}.`;
        throw new ApiRequestError(message, response.status, data && data.details);
    }

    return { data, ms };
}

async function fetchData(endpoint) {
    return (await apiRequest(endpoint)).data;
}


// ========================================
// Small UI helpers
// ========================================

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
}

function showLoading(containerId, message = "Loading data from backend...") {
    const container = document.getElementById(containerId);
    container.replaceChildren(el("p", "loading", message));
}

function showEmpty(container, message) {
    container.replaceChildren(el("p", "empty-state", message));
}

function showError(container, message) {
    container.replaceChildren(el("p", "error-state", message));
}

let noticeTimer;

function showNotice(message, type = "success") {
    const notice = document.getElementById("notice");
    notice.textContent = message;
    notice.className = `notice ${type}`;
    notice.hidden = false;

    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => { notice.hidden = true; }, 5000);
}

function formatDate(isoDate) {
    const [year, month, day] = isoDate.split("-").map(Number);
    return new Date(year, month - 1, day).toLocaleDateString(undefined, {
        day: "numeric", month: "short", year: "numeric"
    });
}

// Adds days to a "YYYY-MM-DD" date string (pure calendar arithmetic).
function addDays(isoDate, days) {
    const [year, month, day] = isoDate.split("-").map(Number);
    const d = new Date(Date.UTC(year, month - 1, day + days));
    return d.toISOString().slice(0, 10);
}

function shortCommit(commit) {
    return /^[0-9a-f]{40}$/.test(commit) ? commit.slice(0, 7) : commit;
}

function formatUptime(totalSeconds) {
    const days = Math.floor(totalSeconds / 86400);
    const hours = Math.floor((totalSeconds % 86400) / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const seconds = totalSeconds % 60;
    const parts = [];
    if (days) parts.push(`${days}d`);
    if (days || hours) parts.push(`${hours}h`);
    if (days || hours || minutes) parts.push(`${minutes}m`);
    parts.push(`${seconds}s`);
    return parts.join(" ");
}

function formatDateTime(isoString) {
    return new Date(isoString).toLocaleString();
}

function timeAgo(isoString) {
    const seconds = Math.max(0, Math.round((Date.now() - new Date(isoString)) / 1000));
    if (seconds < 60) return "just now";
    if (seconds < 3600) return `${Math.floor(seconds / 60)} min ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)} h ago`;
    return `${Math.floor(seconds / 86400)} d ago`;
}

function actionButtons(entity, item) {
    const actions = el("div", "card-actions");

    const edit = el("button", "secondary-btn small", "Edit");
    edit.type = "button";
    edit.addEventListener("click", () => openForm(entity, item));

    const remove = el("button", "danger-btn small", "Delete");
    remove.type = "button";
    remove.addEventListener("click", () => deleteItem(entity, item, remove));

    actions.append(edit, remove);
    return actions;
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

        if (selectedPage === "health" || selectedPage === "dashboard") {
            checkBackendHealth();
        }

    });

});


// ========================================
// Display Courses
// ========================================

function displayCourses(courseData, containerId, { editable = true } = {}) {

    const container = document.getElementById(containerId);

    container.replaceChildren();

    if (courseData.length === 0) {
        showEmpty(container, "No courses found.");
        return;
    }

    courseData.forEach(course => {

        const card = el("article", "course-card");

        card.append(
            el("span", "course-code", course.code),
            el("h3", null, course.name),
            el("p", null, course.description || "No description.")
        );

        const assignmentCount = state.assignments.filter(a => a.course === course.code).length;
        const resourceCount = state.resources.filter(r => r.course === course.code).length;
        card.append(el("p", "meta",
            `${assignmentCount} assignment(s)` +
            (state.resourceFilter ? "" : ` · ${resourceCount} resource(s)`)));

        if (editable) {
            card.append(actionButtons("course", course));
        }

        container.appendChild(card);

    });

}

function applyCourseSearch() {
    const searchText = document.getElementById("course-search").value.toLowerCase();

    const filteredCourses = state.courses.filter(course =>
        course.name.toLowerCase().includes(searchText) ||
        course.code.toLowerCase().includes(searchText) ||
        (course.description || "").toLowerCase().includes(searchText)
    );

    displayCourses(filteredCourses, "course-list");
}

document
    .getElementById("course-search")
    .addEventListener("input", applyCourseSearch);


// ========================================
// Display Assignments
// ========================================

function displayAssignments() {

    const container = document.getElementById("assignment-list");
    container.replaceChildren();

    if (state.assignments.length === 0) {
        showEmpty(container, "No assignments yet. Use “Add Assignment” to create one.");
        return;
    }

    // Soonest deadline first.
    const sorted = [...state.assignments].sort((a, b) => a.due_date.localeCompare(b.due_date));

    sorted.forEach(item => {

        const card = el("article", "item-card");

        const badges = el("div", "badges");
        badges.append(
            el("span", "course-code", item.course),
            el("span", `badge status-${item.status.toLowerCase()}`, item.status)
        );
        if (item.is_overdue) {
            badges.append(el("span", "badge overdue", "Overdue"));
        }

        // days_until_due and is_overdue are calculated by the backend in the
        // application timezone (APP_TIMEZONE), so every user sees the same values.
        const days = item.days_until_due;
        let dueText = `Due ${formatDate(item.due_date)}`;
        if (item.status !== "Closed") {
            if (days > 0) dueText += ` · in ${days} day(s)`;
            else if (days === 0) dueText += " · today";
            else dueText += ` · ${-days} day(s) ago`;
        }

        card.append(
            badges,
            el("h3", null, item.title),
            el("p", null, item.description || "No description."),
            el("p", item.is_overdue ? "meta deadline overdue-text" : "meta deadline", dueText),
            actionButtons("assignment", item)
        );

        container.appendChild(card);

    });

}


// ========================================
// Display Resources
// ========================================

function displayResources() {

    const container = document.getElementById("resource-list");
    container.replaceChildren();

    if (state.resources.length === 0) {
        showEmpty(container, state.resourceFilter
            ? `No resources for ${state.resourceFilter}.`
            : "No resources yet. Use “Add Resource” to create one.");
        return;
    }

    state.resources.forEach(item => {

        const card = el("article", "item-card");

        // Only http(s) links are accepted by the backend; checked again here.
        const link = el("a", "resource-link", item.url);
        if (/^https?:\/\//i.test(item.url)) {
            link.href = item.url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
        }

        card.append(
            el("span", "course-code", item.course),
            el("h3", null, item.title),
            el("p", null, item.description || "No description."),
            link,
            actionButtons("resource", item)
        );

        container.appendChild(card);

    });

}

function updateResourceFilterOptions() {
    const select = document.getElementById("resource-filter");
    const current = state.resourceFilter;

    select.replaceChildren(new Option("All courses", ""));
    state.courses.forEach(course => {
        select.append(new Option(`${course.code} - ${course.name}`, course.code));
    });

    // Keep the current choice if that course still exists.
    if (state.courses.some(course => course.code === current)) {
        select.value = current;
    } else {
        select.value = "";
        state.resourceFilter = "";
    }
}

document
    .getElementById("resource-filter")
    .addEventListener("change", async event => {
        state.resourceFilter = event.target.value;
        await loadResources();
        displayCourses(state.courses.slice(0, 4), "dashboard-courses", { editable: false });
    });

async function loadResources() {
    showLoading("resource-list");
    try {
        const query = state.resourceFilter
            ? `?course=${encodeURIComponent(state.resourceFilter)}`
            : "";
        state.resources = await fetchData(`resources${query}`);
        displayResources();
    } catch (error) {
        showError(document.getElementById("resource-list"),
            `Unable to load resources: ${error.message}`);
    }
}


// ========================================
// Dashboard Statistics and Activities
// ========================================

function updateDashboard(stats) {

    document.getElementById("course-count").textContent = stats.courses;
    document.getElementById("assignment-count").textContent = stats.assignments;
    document.getElementById("resource-count").textContent = stats.resources;

    const breakdown = document.getElementById("assignment-breakdown");
    if (stats.assignments_by_status) {
        const s = stats.assignments_by_status;
        breakdown.textContent =
            `${s.Published} published · ${s.Draft} draft · ${s.Closed} closed` +
            ` · ${stats.overdue_assignments} overdue`;
    } else {
        breakdown.textContent = "";
    }

}

const activityVerbs = {
    created: "Added",
    updated: "Updated",
    deleted: "Deleted",
    loaded: "Loaded"
};

function displayActivities(activities) {

    const list = document.getElementById("activity-list");
    list.replaceChildren();

    if (activities.length === 0) {
        list.append(el("li", "empty-state", "No recent activity."));
        return;
    }

    activities.forEach(activity => {
        const item = el("li", `activity ${activity.action}`);
        const verb = activityVerbs[activity.action] || activity.action;
        const entity = activity.entity === "system" ? "" : ` ${activity.entity}`;

        item.append(
            el("span", "activity-text", `${verb}${entity}: ${activity.title}`),
            el("time", "activity-time", timeAgo(activity.timestamp))
        );
        item.querySelector("time").dateTime = activity.timestamp;
        item.querySelector("time").title = formatDateTime(activity.timestamp);

        list.append(item);
    });

}


// ========================================
// Backend Health Check (real measurement)
// ========================================

function setStatusBadge(id, text, cssClass) {
    const badge = document.getElementById(id);
    badge.textContent = text;
    badge.className = `status ${cssClass}`;
}

let healthCheckRunning = false;

async function checkBackendHealth() {

    if (healthCheckRunning) return;
    healthCheckRunning = true;

    const message = document.getElementById("health-message");
    const button = document.getElementById("health-check");

    setStatusBadge("backend-status", "Checking...", "pending");
    button.disabled = true;
    message.textContent = "";

    const checkedAt = new Date().toLocaleString();

    try {

        const { data, ms } = await apiRequest("health");
        const responseTime = `${Math.round(ms)} ms`;
        const healthy = data && data.status === "healthy";

        setStatusBadge("backend-status", "Available", "online");
        setStatusBadge("dash-backend-status",
            healthy ? "Healthy" : "Unhealthy", healthy ? "online" : "offline");

        const healthStatus = document.getElementById("health-status");
        healthStatus.textContent = data.status;
        healthStatus.className = `status ${healthy ? "online" : "offline"}`;

        document.getElementById("response-time").textContent = responseTime;
        document.getElementById("uptime").textContent = formatUptime(data.uptime_seconds);
        document.getElementById("app-version").textContent = data.version;
        document.getElementById("app-commit").textContent = shortCommit(data.commit);
        document.getElementById("app-commit").title = data.commit;
        document.getElementById("app-environment").textContent = data.environment;
        document.getElementById("app-timezone").textContent =
            `${data.timezone} (today: ${formatDate(data.today)})`;
        document.getElementById("started-at").textContent = formatDateTime(data.started_at);
        document.getElementById("last-checked").textContent = checkedAt;

        document.getElementById("dash-response-time").textContent = responseTime;
        document.getElementById("dash-uptime").textContent = formatUptime(data.uptime_seconds);
        document.getElementById("dash-version").textContent =
            `${data.version} (${shortCommit(data.commit)})`;

        message.textContent =
            `Backend responded with HTTP 200 in ${responseTime}. ` +
            `Data store: ${data.data_store}.`;

    } catch (error) {

        setStatusBadge("backend-status", "Unavailable", "offline");
        setStatusBadge("dash-backend-status", "Unavailable", "offline");

        const healthStatus = document.getElementById("health-status");
        healthStatus.textContent = "unknown";
        healthStatus.className = "status offline";

        ["response-time", "uptime", "app-version", "app-commit",
         "app-environment", "app-timezone", "started-at",
         "dash-response-time", "dash-uptime", "dash-version"]
            .forEach(id => { document.getElementById(id).textContent = "--"; });

        document.getElementById("last-checked").textContent = checkedAt;

        message.textContent =
            `Backend API is unavailable: ${error.message} ` +
            "Please check the backend server.";

        console.error("Health check error:", error);

    } finally {
        button.disabled = false;
        healthCheckRunning = false;
    }

}

document
    .getElementById("health-check")
    .addEventListener("click", checkBackendHealth);


// ========================================
// Add / Edit form (one dialog for all three entities)
// ========================================

const ASSIGNMENT_STATUSES = ["Draft", "Published", "Closed"];

function courseOptions() {
    return state.courses.map(course => ({
        value: course.code,
        label: `${course.code} - ${course.name}`
    }));
}

const formSchemas = {
    course: {
        title: "Course",
        endpoint: "courses",
        fields: [
            { name: "code", label: "Course code", type: "text", maxLength: 10,
              hint: "Letters and digits only, e.g. DEV101" },
            { name: "name", label: "Course name", type: "text", maxLength: 100 },
            { name: "description", label: "Description (optional)", type: "textarea", maxLength: 300 }
        ]
    },
    assignment: {
        title: "Assignment",
        endpoint: "assignments",
        fields: [
            { name: "course", label: "Course", type: "select", options: courseOptions },
            { name: "title", label: "Title", type: "text", maxLength: 100 },
            { name: "description", label: "Description (optional)", type: "textarea", maxLength: 500 },
            { name: "due_date", label: "Deadline", type: "date" },
            { name: "status", label: "Status", type: "select",
              options: () => ASSIGNMENT_STATUSES.map(s => ({ value: s, label: s })) }
        ]
    },
    resource: {
        title: "Resource",
        endpoint: "resources",
        fields: [
            { name: "course", label: "Course", type: "select", options: courseOptions },
            { name: "title", label: "Title", type: "text", maxLength: 100 },
            { name: "url", label: "Link (URL)", type: "url", maxLength: 500,
              hint: "Must start with http:// or https://" },
            { name: "description", label: "Description (optional)", type: "textarea", maxLength: 300 }
        ]
    }
};

const dialog = document.getElementById("form-dialog");
const form = document.getElementById("entity-form");
const formError = document.getElementById("form-error");
const submitButton = document.getElementById("form-submit");

let currentForm = null;   // { entity, item }

function defaultValue(entity, field) {
    if (field.name === "status") return "Draft";
    if (field.name === "due_date") {
        // One week after "today" as reported by the backend (application timezone).
        return state.today ? addDays(state.today, 7) : "";
    }
    if (field.name === "course" && entity === "resource" && state.resourceFilter) {
        return state.resourceFilter;
    }
    return "";
}

function openForm(entity, item = null) {

    const schema = formSchemas[entity];

    if (entity !== "course" && state.courses.length === 0) {
        showNotice("Please add a course first.", "error");
        return;
    }

    currentForm = { entity, item };

    document.getElementById("form-title").textContent =
        `${item ? "Edit" : "Add"} ${schema.title}`;
    submitButton.textContent = item ? "Save Changes" : `Add ${schema.title}`;
    formError.hidden = true;

    const fieldsContainer = document.getElementById("form-fields");
    fieldsContainer.replaceChildren();

    schema.fields.forEach(field => {

        const wrapper = el("div", "form-field");
        const inputId = `field-${field.name}`;

        const label = el("label", null, field.label);
        label.htmlFor = inputId;

        let input;
        if (field.type === "textarea") {
            input = el("textarea");
            input.rows = 3;
        } else if (field.type === "select") {
            input = el("select");
            field.options().forEach(option => {
                input.append(new Option(option.label, option.value));
            });
        } else {
            input = el("input");
            input.type = field.type;
        }

        input.id = inputId;
        input.name = field.name;
        if (field.maxLength) input.maxLength = field.maxLength;

        const value = item ? item[field.name] : defaultValue(entity, field);
        if (value !== undefined && value !== null && value !== "") {
            input.value = value;
        }

        wrapper.append(label, input);

        if (field.hint) {
            wrapper.append(el("small", "field-hint", field.hint));
        }

        const fieldError = el("small", "field-error");
        fieldError.id = `error-${field.name}`;
        wrapper.append(fieldError);

        fieldsContainer.append(wrapper);

    });

    dialog.showModal();
    fieldsContainer.querySelector("input, select, textarea").focus();

}

function closeForm() {
    dialog.close();
    currentForm = null;
}

document.getElementById("form-cancel").addEventListener("click", closeForm);

form.addEventListener("submit", async event => {

    event.preventDefault();
    if (!currentForm) return;

    const { entity, item } = currentForm;
    const schema = formSchemas[entity];

    // Clear old errors.
    formError.hidden = true;
    form.querySelectorAll(".field-error").forEach(node => { node.textContent = ""; });
    form.querySelectorAll(".invalid").forEach(node => node.classList.remove("invalid"));

    const payload = {};
    schema.fields.forEach(field => {
        payload[field.name] = form.elements[field.name].value;
    });

    submitButton.disabled = true;
    const originalText = submitButton.textContent;
    submitButton.textContent = "Saving...";

    try {

        // The backend validates every field and returns messages per field.
        await apiRequest(
            item ? `${schema.endpoint}/${item.id}` : schema.endpoint,
            { method: item ? "PUT" : "POST", body: payload }
        );

        closeForm();
        showNotice(`${schema.title} ${item ? "updated" : "added"} successfully.`);
        await refreshAll();

    } catch (error) {

        formError.textContent = error.message;
        formError.hidden = false;

        if (error.details) {
            Object.entries(error.details).forEach(([name, text]) => {
                const target = document.getElementById(`error-${name}`);
                if (target && typeof text === "string") {
                    target.textContent = text;
                    form.elements[name].classList.add("invalid");
                }
            });
        }

    } finally {
        submitButton.disabled = false;
        submitButton.textContent = originalText;
    }

});


// ========================================
// Delete
// ========================================

async function deleteItem(entity, item, button) {

    const schema = formSchemas[entity];
    const label = entity === "course" ? `${item.code} - ${item.name}` : item.title;

    if (!window.confirm(`Delete ${schema.title.toLowerCase()} "${label}"?`)) {
        return;
    }

    button.disabled = true;
    button.textContent = "Deleting...";

    try {
        await apiRequest(`${schema.endpoint}/${item.id}`, { method: "DELETE" });
        showNotice(`${schema.title} deleted.`);
        await refreshAll();
    } catch (error) {
        showNotice(`Could not delete: ${error.message}`, "error");
        button.disabled = false;
        button.textContent = "Delete";
    }

}

document.querySelectorAll('[data-action="add"]').forEach(button => {
    button.addEventListener("click", () => openForm(button.dataset.entity));
});


// ========================================
// Load everything from the backend
// ========================================

async function refreshAll() {

    const query = state.resourceFilter
        ? `?course=${encodeURIComponent(state.resourceFilter)}`
        : "";

    const [coursesResult, assignmentsResult, resourcesResult, statsResult, activitiesResult] =
        await Promise.allSettled([
            fetchData("courses"),
            fetchData("assignments"),
            fetchData(`resources${query}`),
            fetchData("stats"),
            fetchData("activities")
        ]);

    // Assignments and resources first, so course cards can show counts.
    if (assignmentsResult.status === "fulfilled") {
        state.assignments = assignmentsResult.value;
        displayAssignments();
    } else {
        showError(document.getElementById("assignment-list"),
            `Unable to load assignments: ${assignmentsResult.reason.message}`);
    }

    if (resourcesResult.status === "fulfilled") {
        state.resources = resourcesResult.value;
        displayResources();
    } else {
        showError(document.getElementById("resource-list"),
            `Unable to load resources: ${resourcesResult.reason.message}`);
    }

    if (coursesResult.status === "fulfilled") {
        state.courses = coursesResult.value;
        updateResourceFilterOptions();
        displayCourses(state.courses.slice(0, 4), "dashboard-courses", { editable: false });
        applyCourseSearch();
    } else {
        const text = `Unable to load courses: ${coursesResult.reason.message}`;
        showError(document.getElementById("dashboard-courses"), text);
        showError(document.getElementById("course-list"), text);
    }

    if (statsResult.status === "fulfilled") {
        state.today = statsResult.value.today;
        state.timezone = statsResult.value.timezone;
        updateDashboard(statsResult.value);
    } else {
        updateDashboard({ courses: "--", assignments: "--", resources: "--" });
    }

    if (activitiesResult.status === "fulfilled") {
        displayActivities(activitiesResult.value);
    } else {
        const list = document.getElementById("activity-list");
        list.replaceChildren(el("li", "error-state",
            `Unable to load activities: ${activitiesResult.reason.message}`));
    }

    const failed = [coursesResult, assignmentsResult, resourcesResult, statsResult, activitiesResult]
        .filter(result => result.status === "rejected");
    if (failed.length) {
        showNotice(
            "Some data could not be loaded from the backend. " +
            "Start the backend server and refresh the page.",
            "error");
    }

}


// ========================================
// Initialize Application
// ========================================

async function initializeApp() {

    ["dashboard-courses", "course-list", "assignment-list", "resource-list"]
        .forEach(id => showLoading(id));
    document.getElementById("activity-list")
        .replaceChildren(el("li", "loading", "Loading activities..."));

    await Promise.all([refreshAll(), checkBackendHealth()]);

    // Keep the health information current.
    setInterval(checkBackendHealth, HEALTH_REFRESH_MS);

}


// ========================================
// Start Application
// ========================================

initializeApp();
