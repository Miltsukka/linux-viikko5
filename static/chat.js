const form = document.querySelector('#chat-form');
const input = document.querySelector('#message');
const status = document.querySelector('#status');
const messages = document.querySelector('#messages');
function addMessage(role, content) {
  document.querySelector('#empty')?.remove();
  const article = document.createElement('article');
  article.className = 'message ' + role;
  const name = document.createElement('strong');
  name.textContent = role === 'user' ? 'You' : 'Local AI';
  const p = document.createElement('p');
  p.textContent = content;
  article.append(name, p);
  messages.append(article);
  article.scrollIntoView({block: 'nearest'});
}
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;
  const button = form.querySelector('button');
  button.disabled = true;
  input.disabled = true;
  status.textContent = 'Local model is thinking…';
  try {
    const response = await fetch(form.dataset.endpoint, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({message})});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Request failed');
    addMessage('user', message);
    addMessage('assistant', data.reply);
    input.value = '';
    status.textContent = '';
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
    input.disabled = false;
    input.focus();
  }
});
