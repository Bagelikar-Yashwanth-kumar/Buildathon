async function fetchTasks() {
    let res = await fetch('/api/tasks');
    let tasks = await res.json();
    const taskList = document.getElementById('taskList');
    taskList.innerHTML = '';
    tasks.forEach(t => {
        let li = document.createElement('li');
        li.className = `list-group-item d-flex justify-content-between align-items-center ${t.completed ? 'list-group-item-success' : ''}`;
        li.innerHTML = `<div>
            <strong>${t.title}</strong> <br> ${t.description} <small>(${t.deadline})</small>
        </div>
        <div>
            ${!t.completed ? `<button class="btn btn-sm btn-success" onclick="completeTask(${t.id})">Complete</button>` : ''}
            <button class="btn btn-sm btn-danger" onclick="deleteTask(${t.id})">Delete</button>
        </div>`;
        taskList.appendChild(li);
    });
    updateStats();
}

async function addTask(e) {
    e.preventDefault();
    let title = document.getElementById('title').value;
    let description = document.getElementById('description').value;
    let deadline = document.getElementById('deadline').value;

    await fetch('/api/tasks', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({title, description, deadline})
    });
    document.getElementById('taskForm').reset();
    fetchTasks();
}

async function completeTask(id) {
    await fetch(`/api/tasks/${id}/complete`, {method:'PUT'});
    fetchTasks();
}

async function deleteTask(id) {
    await fetch(`/api/tasks/${id}`, {method:'DELETE'});
    fetchTasks();
}

async function updateStats() {
    let res = await fetch('/api/stats');
    let data = await res.json();
    document.getElementById('total').innerText = data.total;
    document.getElementById('completed').innerText = data.completed;
    document.getElementById('pending').innerText = data.pending;

    progressChart.data.datasets[0].data = [data.completed, data.pending];
    progressChart.update();
}

document.getElementById('taskForm').addEventListener('submit', addTask);

const ctx = document.getElementById('progressChart').getContext('2d');
const progressChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
        labels: ['Completed', 'Pending'],
        datasets: [{
            label: 'Tasks',
            data: [0, 0],
            backgroundColor: ['#28a745', '#ffc107']
        }]
    },
    options: { responsive: true }
});

fetchTasks();