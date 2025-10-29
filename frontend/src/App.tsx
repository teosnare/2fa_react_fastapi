import { useState } from 'react';
import axios from 'axios';
import useDigitInput from 'react-digit-input';
import './Content';
import './App.css';
import Content from './Content';

if (import.meta.env.DEV) {
  axios.defaults.baseURL = import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000';
}

function App() {
  const [username, setUsername] = useState('');
  const [qrImage, setQrImage] = useState<string | null>(null);
  const [step, setStep] = useState('register');
  const [message, setMessage] = useState('');
  const [value, onChange] = useState('');
  const digits = useDigitInput({
    acceptedCharacters: /^[0-9]$/,
    length: 6,
    value,
    onChange,
  });

  const handleRegister = async () => {
    try {
      const response = await axios.post('/api/register',  
        { username: username },
        { responseType: 'blob'}
      );
      // The response is already a blob when responseType is set to 'blob'
      const imageUrl = URL.createObjectURL(response.data);
      setQrImage(imageUrl);
      setStep('verify');
    } catch (err) {
      const errorResponse = (err as any).response;
      // The error response is a blob, so we need to convert it to JSON
      if (errorResponse && errorResponse.data instanceof Blob) {
        if (errorResponse.status == 404) {
          setMessage('Service not available. Please try later.');
          return;
        }
        const errorBlob = errorResponse.data as Blob;
        const errorText = await errorBlob.text();
        try {
          const errorJson = JSON.parse(errorText);
          if (errorJson.detail=="User already exists") {
            setStep('authenticate');
            return;
          }
          setMessage(errorJson.detail || 'Registration failed');
        } catch {
          setMessage(errorText || 'Registration failed');
        }
        return;
      }

    }
  };

  const handleVerify = async () => {
    try {
      const response = await axios.post('/api/verify', {
        username,
        "token": value,
      }, {withCredentials: true});

      setMessage(response.data.message);

      setStep("mainmenu");
            
    } catch (err) {
      setMessage((err as any).response?.data?.detail || 'Verification failed');
    }
  };

  const renderDigitInput = () => {
    return <div className="enter-code">
            <input inputMode="decimal" autoFocus {...digits[0]} />
            <input inputMode="decimal" {...digits[1]} />
            <input inputMode="decimal" {...digits[2]} />
            <input inputMode="decimal" {...digits[3]} />
            <input inputMode="decimal" {...digits[4]} />
            <input inputMode="decimal" {...digits[5]} />
          </div>;
  }

  return (
    <div
      style={{
        padding: 30,
        fontFamily: 'Arial',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '100vh',
        textAlign: 'center',
      }}
    >
      <h1>🔐 2FA with FastAPI + Microsoft Authenticator</h1>

      {step === 'register' && (
        <>
          <input
            placeholder="Enter username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            style={{ padding: 10, width: 200 }}
          />
          <button onClick={handleRegister} style={{ marginTop: 20, padding: 10 }}>
            Register
          </button>
        </>
      )}

      {step === 'verify' && (
        <>
          <p>📲 Scan this QR code with Microsoft Authenticator:</p>
          {qrImage && <img src={qrImage} alt="QR Code" style={{ marginBottom: 20, maxWidth: 300 }} />}
          <br />
          <p>Enter the 6-digit OTP code for validation:</p>
          <>{renderDigitInput()}</>
          <br />
          <button onClick={handleVerify} style={{ marginTop: 20, padding: 10 }}>
            Verify Code
          </button>
        </>
      )}

      {step === 'authenticate' && (
        <>
          <p>
            User <b>{username}</b> already exists.<br/>
            Please enter OTP from Microsoft Authenticator:
          </p>
          <br />
          <>{renderDigitInput()}</>
          <br />
          <button onClick={handleVerify} style={{ marginTop: 20, padding: 10 }}>
            Verify Code
          </button>
        </>
      )}

      {step === 'mainmenu' && (
        <>
        <p>Welcome</p>
        <Content />
        </>
      )}

      {message && <p style={{ marginTop: 20 }}>{message}</p>}
    </div>
  );
}

export default App;
