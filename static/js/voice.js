// 语音识别功能

let mediaRecorder = null;
let audioChunks = [];
let isRecording = false;

// 开始语音输入
async function startVoiceInput(event) {
    const voiceStatus = document.getElementById('voiceStatus');
    const voiceBtn = event ? event.target : document.querySelector('button[onclick*="startVoiceInput"]');
    
    if (isRecording) {
        stopVoiceInput();
        return;
    }
    
    try {
        // 检查浏览器是否支持语音输入
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            throw new Error('您的浏览器不支持语音输入功能');
        }
        
        voiceStatus.textContent = '正在请求麦克风权限...';
        
        // 请求麦克风权限
        const stream = await navigator.mediaDevices.getUserMedia({ 
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true
            } 
        });
        
        // 创建 MediaRecorder
        mediaRecorder = new MediaRecorder(stream, {
            mimeType: MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/ogg'
        });
        audioChunks = [];
        
        mediaRecorder.ondataavailable = (e) => {
            if (e.data.size > 0) {
                audioChunks.push(e.data);
            }
        };
        
        mediaRecorder.onstop = async () => {
            const mimeType = mediaRecorder.mimeType;
            const audioBlob = new Blob(audioChunks, { type: mimeType });
            await sendAudioToServer(audioBlob);
            
            // 停止所有音频轨道
            stream.getTracks().forEach(track => track.stop());
        };
        
        mediaRecorder.start();
        isRecording = true;
        
        voiceStatus.textContent = '🎤 录音中... 点击停止';
        voiceStatus.className = 'recording';
        
        // 更新按钮文字
        if (voiceBtn) {
            voiceBtn.textContent = '⏹ 停止录音';
            voiceBtn.style.backgroundColor = '#EF4444';
        }
        
    } catch (error) {
        console.error('麦克风访问错误:', error);
        let errorMessage = '无法访问麦克风';
        
        if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
            errorMessage = '麦克风权限被拒绝，请在浏览器设置中允许访问麦克风';
        } else if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
            errorMessage = '未找到麦克风设备，请检查是否已连接麦克风';
        } else if (error.name === 'NotReadableError' || error.name === 'TrackStartError') {
            errorMessage = '麦克风被其他应用占用，请关闭其他使用麦克风的应用';
        } else if (error.message) {
            errorMessage = error.message;
        }
        
        voiceStatus.textContent = '❌ ' + errorMessage;
        voiceStatus.className = 'error';
        
        // 显示详细的错误提示
        alert(`麦克风访问失败\n\n${errorMessage}\n\n解决方法：\n1. 点击浏览器地址栏左侧的锁形图标\n2. 找到"麦克风"设置\n3. 选择"允许"\n4. 刷新页面后重试`);
    }
}

// 停止语音输入
function stopVoiceInput() {
    if (mediaRecorder && isRecording) {
        mediaRecorder.stop();
        isRecording = false;
        
        const voiceStatus = document.getElementById('voiceStatus');
        voiceStatus.textContent = '处理中...';
        voiceStatus.className = '';
        
        // 恢复按钮样式
        const voiceBtn = document.querySelector('button[onclick*="startVoiceInput"]');
        if (voiceBtn) {
            voiceBtn.textContent = '🎤 语音输入';
            voiceBtn.style.backgroundColor = '';
        }
    }
}

// 发送音频到服务器进行识别
async function sendAudioToServer(audioBlob) {
    const voiceStatus = document.getElementById('voiceStatus');
    
    try {
        const formData = new FormData();
        formData.append('audio', audioBlob, 'recording.wav');
        
        voiceStatus.textContent = '识别中...';
        
        const response = await fetch('/api/voice/recognize', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (data.success) {
            // 将识别的文本填入输入框
            const preferencesInput = document.getElementById('preferences');
            const currentText = preferencesInput.value;
            preferencesInput.value = currentText + (currentText ? ' ' : '') + data.text;
            
            voiceStatus.textContent = '✓ 识别成功';
            setTimeout(() => {
                voiceStatus.textContent = '';
            }, 2000);
        } else {
            voiceStatus.textContent = '❌ 识别失败: ' + data.message;
        }
    } catch (error) {
        console.error('语音识别失败:', error);
        voiceStatus.textContent = '❌ 识别失败，请检查 API 设置';
    }
    
    // 重置按钮
    const btn = document.querySelector('button[onclick*="startVoiceInput"]');
    if (btn) {
        btn.textContent = '🎤 语音输入';
        btn.style.backgroundColor = '';
    }
}

// 语音输入费用（费用描述语音输入）
async function voiceInputExpense() {
    // TODO: 实现费用的语音输入
    // 可以使用 AI 从语音描述中提取类别和金额
    alert('费用语音输入功能开发中');
}

