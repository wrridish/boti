# Discord Bot Project

## Overview

This is a comprehensive Discord bot built with Python and discord.py that provides invite tracking, giveaway management, and staff administration tools for Discord servers. The bot tracks user invitations, manages giveaways with reaction-based entry, and provides staff role management capabilities. It uses SQLite for data persistence and implements a modular cog-based architecture for organized feature separation.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Architecture
- **Language**: Python 3.x with discord.py framework
- **Architecture Pattern**: Modular cog-based system with event-driven invite tracking
- **Bot Framework**: Discord.py with full intents for comprehensive server monitoring
- **Database Layer**: Custom SQLite wrapper class for data operations
- **Deployment**: Flask-based keep-alive server for hosting on platforms like Replit

### Core Design Decisions

**Modular Cog System**: Each major feature (invites, giveaways, staff management, general commands) is separated into individual cogs for better maintainability and code organization. This allows features to be loaded/unloaded independently.

**Centralized Configuration**: All bot settings including color schemes, emojis, and standard messages are centralized in `config.py`. This provides consistent theming across all bot responses and makes customization easier.

**Event-Driven Invite Tracking**: The bot caches all guild invites on startup and compares invite usage on member joins to accurately track who invited whom. This approach handles Discord's limitation of not directly providing invite source information.

**Database Abstraction**: Custom `Database` class encapsulates all SQLite operations, providing clean async methods for data access and maintaining separation of concerns between bot logic and data persistence.

### Database Schema Design
- **user_invites**: Tracks comprehensive invite statistics (total, left, fake, bonus, claimed)
- **invite_codes**: Stores invite code metadata and usage tracking
- **giveaways**: Manages giveaway lifecycle and participant data
- **staff_actions**: Audit log for staff promotions and demotions

### Command Architecture
The bot supports both slash commands and traditional prefix commands, with slash commands being the primary interface. Commands are organized by feature area and include proper permission checking and error handling.

## External Dependencies

### Core Dependencies
- **discord.py**: Primary Discord API library for bot functionality
- **SQLite3**: Built-in Python database for local data persistence
- **Flask**: Lightweight web server for keep-alive functionality
- **asyncio**: Asynchronous programming support

### Discord API Integration
- **Full Intents**: Requires privileged intents for member join/leave tracking and invite monitoring
- **Slash Commands**: Modern Discord command interface with autocomplete and validation
- **Embed System**: Rich message formatting for consistent bot responses
- **Reaction Handling**: For giveaway entry and interaction systems

### Hosting Requirements
- **Keep-Alive Server**: Flask server prevents bot from sleeping on free hosting platforms
- **Environment Variables**: Bot token and configuration stored securely
- **File System**: Local SQLite database file for persistent storage