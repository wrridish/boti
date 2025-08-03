import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import os
from datetime import datetime, timedelta
from database import Database
from keep_alive import keep_alive

# Start keep-alive server
keep_alive()

# Bot setup for slash commands
intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Initialize database
db = Database()

# Configuration
COLORS = {
    'red': 0xFF0066,
    'green': 0x00FF7F,
    'blue': 0x5865F2,
    'yellow': 0xFFD700,
    'purple': 0x800080,
    'pink': 0xFF69B4,
    'orange': 0xFFAA00
}

EMOJIS = {
    'chart': '📊',
    'arrow_up': '⬆️', 
    'arrow_down': '⬇️',
    'party': '🎉',
    'trophy': '🏆',
    'gift': '🎁',
    'tada': '🎊',
    'ticket': '🎫',
    'check': '✅',
    'cross': '❌',
    'wave': '👋'
}

class InviteBot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = Database()
        self.invite_cache = {}

    async def cache_invites(self, guild):
        """Cache all guild invites for tracking"""
        try:
            invites = await guild.invites()
            self.invite_cache[guild.id] = {invite.code: invite.uses for invite in invites}
        except discord.Forbidden:
            print(f"No permission to view invites in {guild.name}")

    async def handle_member_join(self, member):
        """Handle member join and track invites"""
        guild = member.guild
        print(f"Member {member.display_name} joined {guild.name}")
        
        # Get current invites
        try:
            current_invites = await guild.invites()
            current_dict = {invite.code: invite.uses for invite in current_invites}
            
            # Initialize cache if it doesn't exist
            if guild.id not in self.invite_cache:
                print(f"Initializing invite cache for {guild.name}")
                self.invite_cache[guild.id] = {}
            
            # Compare with cache to find which invite was used
            inviter_found = False
            for code, uses in current_dict.items():
                if code in self.invite_cache[guild.id]:
                    if uses > self.invite_cache[guild.id][code]:
                        # Found the invite that was used
                        invite = discord.utils.get(current_invites, code=code)
                        if invite and invite.inviter:
                            print(f"Invite used by {member.display_name}: {code} by {invite.inviter.display_name}")
                            # Add invite to database
                            await self.db.add_invite(invite.inviter.id, guild.id, member.id)
                            
                            # Send welcome message if channel is set
                            welcome_channel_id = await self.db.get_welcome_channel(guild.id)
                            if welcome_channel_id:
                                channel = guild.get_channel(welcome_channel_id)
                                if channel:
                                    embed = discord.Embed(
                                        title=f"{EMOJIS['wave']} Welcome!",
                                        description=f"Welcome {member.mention} to **{guild.name}**!\n\nInvited by: {invite.inviter.mention}",
                                        color=COLORS['red']
                                    )
                                    embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
                                    await channel.send(embed=embed)
                            inviter_found = True
                            break
                else:
                    # New invite code appeared, check if it has uses
                    if uses > 0:
                        invite = discord.utils.get(current_invites, code=code)
                        if invite and invite.inviter:
                            print(f"New invite used by {member.display_name}: {code} by {invite.inviter.display_name}")
                            await self.db.add_invite(invite.inviter.id, guild.id, member.id)
                            
                            welcome_channel_id = await self.db.get_welcome_channel(guild.id)
                            if welcome_channel_id:
                                channel = guild.get_channel(welcome_channel_id)
                                if channel:
                                    embed = discord.Embed(
                                        title=f"{EMOJIS['wave']} Welcome!",
                                        description=f"Welcome {member.mention} to **{guild.name}**!\n\nInvited by: {invite.inviter.mention}",
                                        color=COLORS['red']
                                    )
                                    embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
                                    await channel.send(embed=embed)
                            inviter_found = True
                            break
            
            if not inviter_found:
                print(f"Could not determine inviter for {member.display_name}")
                # Send welcome without inviter if channel is set
                welcome_channel_id = await self.db.get_welcome_channel(guild.id)
                if welcome_channel_id:
                    channel = guild.get_channel(welcome_channel_id)
                    if channel:
                        embed = discord.Embed(
                            title=f"{EMOJIS['wave']} Welcome!",
                            description=f"Welcome {member.mention} to **{guild.name}**!",
                            color=COLORS['red']
                        )
                        embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
                        await channel.send(embed=embed)
            
            # Update cache
            self.invite_cache[guild.id] = current_dict
            
        except discord.Forbidden:
            print(f"No permission to track invites in {guild.name}")
        except Exception as e:
            print(f"Error tracking invite for {member.display_name}: {e}")

    @app_commands.command(name="invites", description="Check invite statistics for a user")
    async def invites_slash(self, interaction: discord.Interaction, member: discord.Member = None):
        """Check invite statistics"""
        target_member = member if member else interaction.user
        if not isinstance(target_member, discord.Member):
            await interaction.response.send_message("This command can only be used in a server!", ephemeral=True)
            return
        
        # Get user invite stats from database
        stats = await self.db.get_user_invites(target_member.id, interaction.guild.id)
        
        embed = discord.Embed(
            title=f"Invite Stats for {target_member.display_name}",
            color=COLORS['red']
        )
        
        # Format exactly like the image
        embed.description = f"**Joined:** {stats.get('total', 0)}\n**Left:** {stats.get('left', 0)}\n**Fake Invites (accounts < 7 days):** {stats.get('fake', 0)}\n**Net Invites:** {stats.get('net', 0)}"
        embed.set_thumbnail(url=target_member.avatar.url if target_member.avatar else target_member.default_avatar.url)
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="claimcheck", description="Check how many invites a user has claimed")
    async def claimcheck_slash(self, interaction: discord.Interaction, member: discord.Member = None):
        """Check claimed invites"""
        target_member = member if member else interaction.user
        if not isinstance(target_member, discord.Member):
            await interaction.response.send_message("This command can only be used in a server!", ephemeral=True)
            return
        
        # Get claimed invites from database
        stats = await self.db.get_user_invites(target_member.id, interaction.guild.id)
        claimed = stats.get('claimed', 0)
        
        embed = discord.Embed(
            title=f"{EMOJIS['chart']} Claim Check",
            description=f"@{target_member.display_name} has claimed **{claimed}** invite{'s' if claimed != 1 else ''}.",
            color=COLORS['blue']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="addclaims", description="Add claims to a user")
    @app_commands.describe(member="The member to add claims to", amount="Number of claims to add")
    async def addclaims_slash(self, interaction: discord.Interaction, member: discord.Member, amount: int):
        """Add claims to a user"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage claims!", ephemeral=True)
            return
            
        if amount <= 0:
            await interaction.response.send_message("Amount must be greater than 0!", ephemeral=True)
            return
        
        # Add claims to database
        await self.db.add_claims(member.id, interaction.guild.id, amount)
        
        embed = discord.Embed(
            title="✅ Claims Added",
            description=f"Added **{amount}** claim{'s' if amount != 1 else ''} to {member.mention}",
            color=COLORS['green']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="removeclaims", description="Remove claims from a user")
    @app_commands.describe(member="The member to remove claims from", amount="Number of claims to remove")
    async def removeclaims_slash(self, interaction: discord.Interaction, member: discord.Member, amount: int):
        """Remove claims from a user"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage claims!", ephemeral=True)
            return
            
        if amount <= 0:
            await interaction.response.send_message("Amount must be greater than 0!", ephemeral=True)
            return
        
        # Remove claims from database
        await self.db.remove_claims(member.id, interaction.guild.id, amount)
        
        embed = discord.Embed(
            title="❌ Claims Removed",
            description=f"Removed **{amount}** claim{'s' if amount != 1 else ''} from {member.mention}",
            color=COLORS['red']
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="leaderboard", description="Display invite leaderboard")
    async def leaderboard_slash(self, interaction: discord.Interaction, limit: int = 10):
        """Display invite leaderboard"""
        if limit > 25:
            limit = 25
            
        leaderboard = await self.db.get_invite_leaderboard(interaction.guild.id, limit)
        
        if not leaderboard:
            await interaction.response.send_message("No invite data found!")
            return
            
        embed = discord.Embed(
            title=f"{EMOJIS['trophy']} Invite Leaderboard",
            color=COLORS['yellow']
        )
        
        description = ""
        for i, entry in enumerate(leaderboard, 1):
            try:
                user = self.bot.get_user(entry['user_id'])
                username = f"<@{entry['user_id']}>"
                
                # Format exactly like the image
                net = entry.get('net', 0)
                total = entry.get('total', 0)
                left = entry.get('left', 0)
                
                description += f"**{i}.** {username} → **{net}** (joined: {total}, left: {left})\n"
            except:
                continue
                
        embed.description = description
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="promote", description="Promote a user to a specific role")
    @app_commands.describe(member="The member to promote", role="The role to assign")
    async def promote_slash(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        """Promote a user"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_roles:
            await interaction.response.send_message("You don't have permission to manage roles!", ephemeral=True)
            return
            
        try:
            await member.add_roles(role)
            
            # Record staff action
            await self.db.add_staff_action(
                interaction.guild.id, member.id, "PROMOTION", 
                "Member", role.name, interaction.user.id
            )
            
            # Create embed
            embed = discord.Embed(
                title=f"{EMOJIS['arrow_up']} Staff Promotion {EMOJIS['arrow_up']}",
                color=COLORS['green']
            )
            
            embed.description = f"<@{member.id}> Has Been **PROMOTED** to {role.mention}"
            embed.add_field(name="Promoted By:", value=f"@{interaction.user.display_name}", inline=False)
            
            # Add timestamp
            now = datetime.now()
            embed.add_field(
                name="Updated by:",
                value=f"{interaction.user.display_name} • {now.strftime('%-m/%-d/%y, %-I:%M %p')}",
                inline=False
            )
            
            embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
            
            await interaction.response.send_message(embed=embed)
            
        except discord.Forbidden:
            await interaction.response.send_message("I don't have permission to assign that role!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Error promoting user: {e}", ephemeral=True)

    @app_commands.command(name="demote", description="Demote a user from a specific role")
    @app_commands.describe(member="The member to demote", role="The role to remove (optional)")
    async def demote_slash(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role = None):
        """Demote a user"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_roles:
            await interaction.response.send_message("You don't have permission to manage roles!", ephemeral=True)
            return
            
        try:
            if role is None:
                roles = [r for r in member.roles if r.name != "@everyone"]
                if not roles:
                    await interaction.response.send_message("User has no roles to remove!", ephemeral=True)
                    return
                role = max(roles, key=lambda r: r.position)
            
            await member.remove_roles(role)
            
            # Record staff action
            await self.db.add_staff_action(
                interaction.guild.id, member.id, "DEMOTION", 
                role.name, "Member", interaction.user.id
            )
            
            # Create embed
            embed = discord.Embed(
                title=f"{EMOJIS['arrow_down']} Staff Demotion {EMOJIS['arrow_down']}",
                color=COLORS['red']
            )
            
            embed.description = f"<@{member.id}> Has Been **DEMOTED** to @Member"
            embed.add_field(name="Demoted By:", value=f"@{interaction.user.display_name}", inline=False)
            
            # Add timestamp
            now = datetime.now()
            embed.add_field(
                name="Updated by:",
                value=f"{interaction.user.display_name} • {now.strftime('%-m/%-d/%y, %-I:%M %p')}",
                inline=False
            )
            
            embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
            
            await interaction.response.send_message(embed=embed)
            
        except discord.Forbidden:
            await interaction.response.send_message("I don't have permission to remove that role!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"Error demoting user: {e}", ephemeral=True)

    # gstart command moved to GiveawaySystem cog

    @app_commands.command(name="setwelcome", description="Set the welcome channel")
    @app_commands.describe(channel="The channel for welcome messages")
    async def setwelcome_slash(self, interaction: discord.Interaction, channel: discord.TextChannel):
        """Set welcome channel"""
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to manage server settings!", ephemeral=True)
            return
        
        await self.db.set_welcome_channel(interaction.guild.id, channel.id)
        
        embed = discord.Embed(
            title="✅ Welcome Channel Set",
            description=f"Welcome messages will now be sent to {channel.mention}",
            color=COLORS['green']
        )
        
        await interaction.response.send_message(embed=embed)

# Global bot events
@bot.event
async def on_ready():
    print(f'{bot.user} has logged in!')
    await db.create_tables()
    
    # Add the cogs
    await bot.add_cog(InviteBot(bot))
    
    # Load giveaway system
    from cogs.giveaways import GiveawaySystem
    await bot.add_cog(GiveawaySystem(bot))
    
    # Cache invites for all guilds
    invite_cog = bot.get_cog('InviteBot')
    if invite_cog:
        print("Caching invites for all guilds...")
        for guild in bot.guilds:
            try:
                await invite_cog.cache_invites(guild)
                print(f"Cached invites for {guild.name}")
            except Exception as e:
                print(f"Failed to cache invites for {guild.name}: {e}")
    
    # Sync slash commands
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash commands")
    except Exception as e:
        print(f"Failed to sync commands: {e}")
    
    print("Bot is ready!")

@bot.event
async def on_member_join(member):
    """Handle member join events"""
    invite_cog = bot.get_cog('InviteBot')
    if invite_cog:
        await invite_cog.handle_member_join(member)

@bot.event
async def on_invite_create(invite):
    """Track new invites"""
    invite_cog = bot.get_cog('InviteBot')
    if invite_cog:
        await invite_cog.cache_invites(invite.guild)

@bot.event
async def on_invite_delete(invite):
    """Track deleted invites"""
    invite_cog = bot.get_cog('InviteBot')
    if invite_cog:
        await invite_cog.cache_invites(invite.guild)

# Old giveaway handling removed - now using GiveawaySystem cog

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors"""
    if isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("You don't have permission to use this command!")
    else:
        print(f"Command error: {error}")

# Test command for verification
@bot.tree.command(name="test", description="Test if the bot is working")
async def test_command(interaction: discord.Interaction):
    """Test command"""
    embed = discord.Embed(
        title="🤖 Bot Status",
        description="Bot is working perfectly!\n\n**Available Slash Commands:**\n`/invites` - Check invite stats\n`/leaderboard` - View invite leaderboard\n`/claimcheck` - Check claimed invites\n`/promote` - Promote a user\n`/demote` - Demote a user\n`/gstart` - Start a giveaway\n`/setwelcome` - Set welcome channel",
        color=COLORS['blue']
    )
    await interaction.response.send_message(embed=embed)

# Run the bot
if __name__ == "__main__":
    token = os.getenv('DISCORD_TOKEN')
    if not token:
        print("❌ DISCORD_TOKEN environment variable not found!")
        print("Please set your Discord bot token in the environment variables.")
        exit(1)
    
    print("🚀 Starting Discord bot...")
    try:
        bot.run(token)
    except discord.LoginFailure:
        print("❌ Invalid Discord token! Please check your DISCORD_TOKEN environment variable.")
    except Exception as e:
        print(f"❌ Error starting bot: {e}")
