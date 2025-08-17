import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AppBar,
  Toolbar,
  Typography,
  Button,
  IconButton,
  Box,
  Menu,
  MenuItem,
  Avatar,
} from '@mui/material';
import AccountCircleIcon from '@mui/icons-material/AccountCircle';
import LanguageIcon from '@mui/icons-material/Language';
import { useAuth } from '../hooks/useAuth';
import { useLanguage } from '../hooks/useLanguage';

const Navbar = () => {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { language, setLanguage } = useLanguage();
  const [anchorEl, setAnchorEl] = React.useState(null);

  const handleNavigate = (path) => {
    navigate(path);
  };

  const languages = [
    { value: 'hi', label: 'Hindi' },
    { value: 'en', label: 'English' },
    { value: 'bn', label: 'Bengali' },
    { value: 'te', label: 'Telugu' },
    { value: 'ta', label: 'Tamil' },
  ];

  const handleMenu = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleLanguageChange = (lang) => {
    setLanguage(lang);
    handleClose();
  };

  return (
    <AppBar position="static">
      <Toolbar>
        <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
          Rural Healthcare AI
        </Typography>
        
        {user ? (
          <Box>
            <IconButton
              color="inherit"
              onClick={handleMenu}
              size="large"
            >
              <LanguageIcon />
            </IconButton>
            <Menu
              anchorEl={anchorEl}
              open={Boolean(anchorEl)}
              onClose={handleClose}
            >
              {languages.map((lang) => (
                <MenuItem
                  key={lang.value}
                  onClick={() => handleLanguageChange(lang.value)}
                  selected={language === lang.value}
                >
                  {lang.label}
                </MenuItem>
              ))}
            </Menu>

            <IconButton
              color="inherit"
              onClick={handleMenu}
              size="large"
            >
              <Avatar alt={user.name} sx={{ bgcolor: '#1976d2' }}>
                {user.name[0]}
              </Avatar>
            </IconButton>
            <Menu
              anchorEl={anchorEl}
              open={Boolean(anchorEl)}
              onClose={handleClose}
            >
              <MenuItem onClick={() => handleNavigate('/profile')}>
                Profile
              </MenuItem>
              <MenuItem onClick={() => handleNavigate('/medical-history')}>
                Medical History
              </MenuItem>
              <MenuItem onClick={logout}>
                Logout
              </MenuItem>
            </Menu>
          </Box>
        ) : (
          <Box>
            <Button color="inherit" onClick={() => {handleNavigate('/login'); handleClose();}}>
              Login
            </Button>
            <Button color="inherit" onClick={() => {handleNavigate('/register'); handleClose();}}>
              Register
            </Button>
          </Box>
        )}
      </Toolbar>
    </AppBar>
  );
};

export default Navbar;
