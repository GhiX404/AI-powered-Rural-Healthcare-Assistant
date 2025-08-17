import React from 'react';
import { Link } from 'react-router-dom';
import { Button, Typography, Container, Box } from '@mui/material';

const LandingPage = () => {
  return (
    <Container
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        height: '100vh',
        textAlign: 'center',
      }}
    >
      <Typography variant="h2" component="h1" gutterBottom>
        Medi-samvaad
      </Typography>
      <Typography variant="h5" component="h2" gutterBottom>
        Your Health, Your Language
      </Typography>
      <Box sx={{ mt: 4 }}>
        <Button
          component={Link}
          to="/login"
          variant="contained"
          color="primary"
          sx={{ mr: 2 }}
        >
          Login
        </Button>
        <Button
          component={Link}
          to="/register"
          variant="outlined"
          color="primary"
        >
          Register
        </Button>
      </Box>
    </Container>
  );
};

export default LandingPage;
