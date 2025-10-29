import React, { useState, useEffect } from "react";
import axios from "axios";

const Content = () => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await axios.post("/api/me", {}, {withCredentials: true});
        setUser(response.data);
        console.log(response);
      } catch (err:any) {
        setError(err.message || "Errore durante il caricamento");
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []); // [] -> esegue il caricamento solo una volta al montaggio

  if (loading) return <p>Caricamento...</p>;
  if (error) return <p>Errore: {error}</p>;

  return (
    <div>
      <p>{JSON.stringify(user)}</p>
    </div>
  );
};

export default Content;
