document.addEventListener('DOMContentLoaded', () => {
    const chatContainer = document.getElementById('chat-container');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');
    const uploadBtn = document.getElementById('upload-btn');
    const videoUpload = document.getElementById('video-upload');

    // Auto-scroll to bottom
    const scrollToBottom = () => {
        chatContainer.scrollTop = chatContainer.scrollHeight;
    };

    // Add message to chat
    const addMessage = (text, isUser = false, isHtml = false) => {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user-message' : 'system-message'}`;

        const avatarIcon = isUser ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-robot"></i>';

        messageDiv.innerHTML = `
            <div class="avatar">
                ${avatarIcon}
            </div>
            <div class="content">
                ${isHtml ? text : `<p>${text}</p>`}
            </div>
        `;

        chatContainer.appendChild(messageDiv);
        scrollToBottom();
    };

    // Add loading indicator
    const addLoading = () => {
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'message system-message loading-msg';
        loadingDiv.innerHTML = `
            <div class="avatar">
                <i class="fa-solid fa-robot"></i>
            </div>
            <div class="content">
                <div class="typing-indicator">
                    <div class="dot"></div>
                    <div class="dot"></div>
                    <div class="dot"></div>
                </div>
            </div>
        `;
        chatContainer.appendChild(loadingDiv);
        scrollToBottom();
        return loadingDiv;
    };

    // Remove loading indicator
    const removeLoading = (loadingDiv) => {
        if (loadingDiv) {
            loadingDiv.remove();
        }
    };

    // Generate random session ID
    const sessionId = 'session_' + Math.random().toString(36).substr(2, 9);

    // Handle text message
    const handleSendMessage = async () => {
        const text = userInput.value.trim();
        if (!text) return;

        addMessage(text, true);
        userInput.value = '';

        const loading = addLoading();

        try {
            const response = await fetch('/chat/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: text,
                    session_id: sessionId
                }),
            });

            const data = await response.json();
            removeLoading(loading);

            if (data.error) {
                addMessage(`Error: ${data.error}`);
            } else {
                // Convert newlines to <br> for simple formatting
                const formattedResponse = data.response.replace(/\n/g, '<br>');
                addMessage(formattedResponse, false, true);
            }
        } catch (error) {
            removeLoading(loading);
            addMessage('Sorry, something went wrong. Please try again.');
            console.error('Error:', error);
        }
    };

    // Handle file upload
    const handleFileUpload = async (file) => {
        if (!file) return;

        // Create object URL for preview
        const fileUrl = URL.createObjectURL(file);

        // Display uploaded video
        const videoHtml = `
            <p>Uploaded video: ${file.name}</p>
            <video controls src="${fileUrl}" style="max-width: 100%; border-radius: 8px; margin-top: 10px;"></video>
        `;
        addMessage(videoHtml, true, true);

        const loading = addLoading();

        const formData = new FormData();
        formData.append('video', file);

        try {
            const response = await fetch('/analyze/', {
                method: 'POST',
                body: formData,
            });

            const data = await response.json();
            removeLoading(loading);

            if (data.error) {
                addMessage(`Error analyzing video: ${data.error}`);
            } else {
                let messageContent = data.feedback.replace(/\n/g, '<br>');

                if (data.video_url) {
                    messageContent += `
                        <div style="margin-top: 20px;">
                            <p><strong>Analyzed Video:</strong></p>
                            <video controls src="${data.video_url}" style="max-width: 100%; border-radius: 8px;"></video>
                            <div style="margin-top: 10px;">
                                <a href="${data.video_url}" download="analyzed_video.mp4" class="download-btn" style="
                                    display: inline-block;
                                    padding: 8px 16px;
                                    background-color: #4CAF50;
                                    color: white;
                                    text-decoration: none;
                                    border-radius: 4px;
                                    font-size: 14px;
                                ">Download Video <i class="fa-solid fa-download"></i></a>
                            </div>
                        </div>
                    `;
                }

                addMessage(messageContent, false, true);
            }
        } catch (error) {
            removeLoading(loading);
            addMessage('Error uploading video.');
            console.error('Error:', error);
        }
    };

    // Event Listeners
    sendBtn.addEventListener('click', handleSendMessage);

    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            handleSendMessage();
        }
    });

    uploadBtn.addEventListener('click', () => {
        videoUpload.click();
    });

    videoUpload.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileUpload(e.target.files[0]);
            // Reset input so same file can be selected again if needed
            videoUpload.value = '';
        }
    });
});
