import motor.motor_asyncio
import pytz
import logging
from config import Config
from datetime import timedelta, datetime, date, timezone
from Deng_Enxi.Functions.auto_rename_utils import send_log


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

    async def get_metadata(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('metadata') if user and user.get('metadata') else 'Off'

    async def set_metadata(self, user_id, metadata):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'metadata': metadata}}, upsert=True)

    async def get_title(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('title') if user and user.get('title'
            ) else 'CantarellaBots'

    async def set_title(self, user_id, title):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {'title':
            title}}, upsert=True)

    async def get_author(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('author') if user and user.get('author'
            ) else 'CantarellaBots'

    async def set_author(self, user_id, author):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {'author':
            author}}, upsert=True)

    async def get_artist(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('artist') if user and user.get('artist'
            ) else 'CantarellaBots'

    async def set_artist(self, user_id, artist):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {'artist':
            artist}}, upsert=True)

    async def get_audio(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('audio') if user and user.get('audio'
            ) else 'CantarellaBots'

    async def set_audio(self, user_id, audio):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {'audio':
            audio}}, upsert=True)

    async def get_subtitle(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('subtitle') if user and user.get('subtitle'
            ) else 'CantarellaBots'

    async def set_subtitle(self, user_id, subtitle):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'subtitle': subtitle}}, upsert=True)

    async def get_video(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('video') if user and user.get('video'
            ) else 'CantarellaBots'

    async def set_video(self, user_id, video):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {'video':
            video}}, upsert=True)

    async def get_encoded_by(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('encoded_by') if user and user.get('encoded_by'
            ) else 'CantarellaBots'

    async def set_encoded_by(self, user_id, encoded_by):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'encoded_by': encoded_by}}, upsert=True)

    async def get_custom_tag(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('custom_tag') if user and user.get('custom_tag'
            ) else 'CantarellaBots'

    async def set_custom_tag(self, user_id, custom_tag):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'custom_tag': custom_tag}}, upsert=True)

    async def get_comment(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('comment') if user and user.get('comment'
            ) else 'CantarellaBots'

    async def set_comment(self, user_id, comment):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'comment': comment}}, upsert=True)

    async def get_dubbed_by(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('dubbed_by') if user and user.get('dubbed_by'
            ) else 'CantarellaBots'

    async def set_dubbed_by(self, user_id, dubbed_by):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'dubbed_by': dubbed_by}}, upsert=True)

    async def get_channel(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('channel') if user and user.get('channel'
            ) else 'CantarellaBots'

    async def set_channel(self, user_id, channel):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'channel': channel}}, upsert=True)

    async def get_website(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('website') if user and user.get('website'
            ) else 'CantarellaBots'

    async def set_website(self, user_id, website):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'website': website}}, upsert=True)

    async def get_copyright(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('copyright') if user and user.get('copyright'
            ) else 'CantarellaBots'

    async def set_copyright(self, user_id, copyright):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'copyright': copyright}}, upsert=True)

    async def get_publisher(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('publisher') if user and user.get('publisher'
            ) else 'CantarellaBots'

    async def set_publisher(self, user_id, publisher):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'publisher': publisher}}, upsert=True)

    async def get_encoder(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('encoder') if user and user.get('encoder'
            ) else 'CantarellaBots'

    async def set_encoder(self, user_id, encoder):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'encoder': encoder}}, upsert=True)

    async def get_source(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('source') if user and user.get('source'
            ) else 'CantarellaBots'

    async def set_source(self, user_id, source):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {'source':
            source}}, upsert=True)

    async def get_studio(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('studio') if user and user.get('studio'
            ) else 'CantarellaBots'

    async def set_studio(self, user_id, studio):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {'studio':
            studio}}, upsert=True)

    async def get_official_site(self, user_id):
        user = await self.col.find_one({'_id': int(user_id)})
        return user.get('official_site') if user and user.get('official_site'
            ) else 'CantarellaBots'

    async def set_official_site(self, user_id, official_site):
        await self.col.update_one({'_id': int(user_id)}, {'$set': {
            'official_site': official_site}}, upsert=True)


metadata_db = Seishiro(Config.MONGODB_URI, Config.DATABASE_NAME)
