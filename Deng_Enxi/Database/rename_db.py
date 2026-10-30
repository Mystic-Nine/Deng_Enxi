import motor.motor_asyncio
import logging
from config import Config
from datetime import timezone


class Seishiro:

    def __init__(self, uri, database_name):
        try:
            self._client = motor.motor_asyncio.AsyncIOMotorClient(uri)
            self._client.server_info()
            logging.info('Successfully connected to MongoDB')
        except Exception as e:
            logging.error(f'Failed to connect to MongoDB: {e}')
            raise e
        self.database = self._client[database_name]
        self.col = self.database.users
        self.timezone = timezone.utc

    async def is_user_exist(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return bool(user)

    def new_user(self, user_id, username=None):
        return {
            '_id': int(user_id),
            'username': username,
            'file_id': None,
            'upload_dest': 'Telegram',
            'format_template': None,
            'media_preference': None
        }

    async def ensure_user_exists(self, user_id, username=None):
        """Ensure user exists in database before operations"""
        if not await self.is_user_exist(user_id):
            user = self.new_user(user_id, username)
            try:
                await self.col.insert_one(user)
                logging.info(f'User {user_id} created in database')
                return True
            except Exception as e:
                logging.error(f'Error creating user {user_id}: {e}')
                return False
        return True

    async def update_user(self, user_data):
        await self.col.update_one({'_id': user_data['_id']}, {'$set':
            user_data}, upsert=True)

    async def set_thumbnail(self, id, file_id):
        try:
            await self.col.update_one({'_id': int(id)}, {'$set': {'file_id': file_id}}, upsert=True)
        except Exception as e:
            logging.error(f'Error setting thumbnail for user {id}: {e}')

    async def get_thumbnail(self, id):
        try:
            user = await self.col.find_one({'_id': int(id)})
            return user.get('file_id', None) if user else None
        except Exception as e:
            logging.error(f'Error getting thumbnail for user {id}: {e}')
            return None

    async def get_caption(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('caption') if user and user.get('caption') else None

    async def set_caption(self, user_id, caption):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'caption': caption}}, upsert=True)

    async def get_upload_dest(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('upload_dest') if user and user.get('upload_dest'
            ) else 'Telegram'

    async def set_upload_dest(self, user_id, dest):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'upload_dest': dest}}, upsert=True)

    async def get_format_template(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('format_template') if user and user.get(
            'format_template') else None

    async def set_format_template(self, user_id, format_template):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'format_template': format_template}}, upsert=True)

    async def get_media_preference(self, user_id):
        try:
            user = await self.col.find_one({'_id': int(user_id)})
            if user:
                if user.get('media_preference'):
                    return user.get('media_preference')
                if 'user_settings' in user and isinstance(user['user_settings'], dict):
                    send_as = user['user_settings'].get('send_as')
                    if send_as:
                        return send_as.lower()
        except Exception as e:
            logging.error(f'Error getting media preference for {user_id}: {e}')
        return 'document'

    async def set_media_preference(self, user_id, media_preference):
        send_as = media_preference.capitalize() if media_preference in ['document', 'video', 'audio'] else media_preference
        await self.col.update_one(
            {'_id': int(user_id)},
            {'$set': {
                'media_preference': media_preference,
                'user_settings.send_as': send_as
            }},
            upsert=True
        )

    async def get_gdrive_id(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('gdrive_id') if user and user.get('gdrive_id') else None

    async def set_gdrive_id(self, user_id, gdrive_id):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'gdrive_id': gdrive_id}}, upsert=True)

    async def get_token_pickle(self):
        doc = await self.database.settings.find_one({'_id': 'token_pickle'})
        if doc and 'data' in doc:
            return doc['data']
        return None

    async def set_token_pickle(self, token_bytes):
        await self.database.settings.update_one(
            {'_id': 'token_pickle'},
            {'$set': {'data': token_bytes}},
            upsert=True
        )
        try:
            with open('token.pickle', 'wb') as f:
                f.write(token_bytes)
        except Exception as e:
            logging.error(f'Error writing token.pickle to disk: {e}')

    async def get_user_settings(self, user_id):
        defaults = {
            "crf": 27,
            "resolution": "480p",
            "preset": "veryfast",
            "tune": "none",
            "vcodec": "libx264",
            "acodec": "Opus",
            "abitrate": "48k",
            "auto_encode": True,
            "send_as": "Document"
        }
        try:
            user = await self.col.find_one({'_id': int(user_id)})
            if user:
                if 'user_settings' in user and isinstance(user['user_settings'], dict):
                    saved = user['user_settings']
                    defaults.update(saved)
                if ('user_settings' not in user or 'send_as' not in user.get('user_settings', {})) and user.get('media_preference'):
                    defaults['send_as'] = user['media_preference'].capitalize()
        except Exception as e:
            logging.error(f'Error getting user settings for {user_id}: {e}')
        return defaults

    async def set_user_setting(self, user_id, setting_key, setting_value):
        try:
            update_data = {f'user_settings.{setting_key}': setting_value}
            if setting_key == "send_as":
                update_data['media_preference'] = str(setting_value).lower()
            await self.col.update_one(
                {'_id': int(user_id)},
                {'$set': update_data},
                upsert=True
            )
        except Exception as e:
            logging.error(f'Error setting user setting {setting_key} for {user_id}: {e}')


rename_db = Seishiro(Config.MONGODB_URI, Config.DATABASE_NAME)
