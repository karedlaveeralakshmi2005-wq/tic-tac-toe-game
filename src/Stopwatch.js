import React, { useState, useEffect } from 'react';

const Stopwatch = () => {
  const [time, setTime] = useState(() => {
    // Retrieve the elapsed time from localStorage or default to 0
    return parseInt(localStorage.getItem('elapsedTime')) || 0;
  });
  const [running, setRunning] = useState(false);

  useEffect(() => {
    let timer;
    if (running) {
      timer = setInterval(() => {
        setTime((prevTime) => {
          const newTime = prevTime + 1;
          // Store the elapsed time in localStorage
          localStorage.setItem('elapsedTime', newTime.toString());
          return newTime;
        });
      }, 1000);
    } else if (!running) {
      clearInterval(timer);
    }
    return () => clearInterval(timer);
  }, [running]);

  const formatTime = (seconds) => {
    const getMinutes = `0${Math.floor(seconds / 60)}`.slice(-2);
    const getSeconds = `0${seconds % 60}`.slice(-2);
    return `${getMinutes}:${getSeconds}`;
  };

  const startStopwatch = () => setRunning(true);
  const stopStopwatch = () => setRunning(false);
  const resetStopwatch = () => {
    // Clear the elapsed time in localStorage
    localStorage.removeItem('elapsedTime');
    setRunning(false);
    setTime(0);
  };

  return (
    <div className="stopwatch">
      <div className="time">{formatTime(time)}</div>
      <div className="buttons">
        <button onClick={startStopwatch}>Start</button>
        <button onClick={stopStopwatch}>Stop</button>
        <button onClick={resetStopwatch}>Reset</button>
      </div>
    </div>
  );
};

export default Stopwatch;

