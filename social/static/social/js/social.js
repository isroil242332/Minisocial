document.addEventListener('DOMContentLoaded', () => {
    const csrfToken = getCookie('csrftoken');

    // Лайки
    document.querySelectorAll('.like-form').forEach(form => {
        form.addEventListener('submit', event => {
            event.preventDefault();
            fetch(form.action, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => response.json())
            .then(data => {
                const button = form.querySelector('.like-btn');
                const countSpan = form.querySelector('.like-count');
                if (countSpan) {
                    countSpan.textContent = data.count;
                }
                if (data.liked) {
                    button.classList.remove('btn-outline-danger');
                    button.classList.add('btn-danger');
                } else {
                    button.classList.remove('btn-danger');
                    button.classList.add('btn-outline-danger');
                }
            })
            .catch(error => console.error('Like error:', error));
        });
    });

    // Комментарии
    document.querySelectorAll('.comment-form').forEach(form => {
        form.addEventListener('submit', event => {
            event.preventDefault();
            const input = form.querySelector('input[name="content"]');
            if (!input) return;

            const content = input.value.trim();
            if (!content) return;

            fetch(form.action, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                    'X-Requested-With': 'XMLHttpRequest',
                    'Content-Type': 'application/x-www-form-urlencoded'
                },
                body: new URLSearchParams({ content })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    const commentsContainer = form.previousElementSibling;
                    if (commentsContainer) {
                        const newComment = document.createElement('div');
                        newComment.className = 'mb-1';
                        newComment.innerHTML = `<small><strong>${data.author}</strong>: ${data.content}</small>`;
                        commentsContainer.prepend(newComment);
                    }
                    input.value = '';
                }
            })
            .catch(error => console.error('Comment error:', error));
        });
    });
});

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}