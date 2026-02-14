import requests
import json
import warnings
import time
from datetime import datetime
warnings.filterwarnings('ignore')

class GigaChatClient:
    def __init__(self, client_id, client_secret, rquid):
        """
        Инициализация клиента GigaChat API
        
        Args:
            client_id: Client ID для авторизации
            client_secret: Client Secret для авторизации
            rquid: Уникальный идентификатор запроса
        """
        self.auth_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        self.chat_url = "https://gigachat.devices.sberbank.ru/api/v1/chat/completions"
        self.client_id = client_id
        self.client_secret = client_secret
        self.rquid = rquid
        self.access_token = None
        self.token_expiry = 0  # Время истечения токена в timestamp (миллисекунды)
        
    def _get_auth_header(self):
        """Создание заголовка Authorization для получения токена"""
        import base64
        
        # Кодируем client_id:client_secret в base64
        credentials = f"{self.client_id}:{self.client_secret}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        return f'Basic {encoded_credentials}'
    
    def get_access_token(self):
        """Получение нового access token"""
        try:
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Accept': 'application/json',
                'RqUID': self.rquid,
                'Authorization': self._get_auth_header()
            }
            
            payload = {'scope': 'GIGACHAT_API_PERS'}
            
            response = requests.post(
                self.auth_url, 
                headers=headers, 
                data=payload, 
                verify=False,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.access_token = data.get('access_token')
                self.token_expiry = data.get('expires_at', 0)
                
                # Конвертируем время истечения в читаемый формат
                expiry_time = datetime.fromtimestamp(self.token_expiry / 1000)
                print(f"✅ Токен получен успешно!")
                print(f"   Действителен до: {expiry_time}")
                return True
            else:
                print(f"❌ Ошибка получения токена: {response.status_code}")
                print(f"   Ответ: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ Исключение при получении токена: {str(e)}")
            return False
    
    def is_token_valid(self):
        """Проверка, действителен ли текущий токен"""
        if not self.access_token:
            return False
        
        # Добавляем запас времени в 5 минут (300000 миллисекунд)
        current_time = int(time.time() * 1000)
        return current_time < (self.token_expiry - 300000)
    
    def ensure_valid_token(self):
        """Гарантирует, что у нас есть действительный токен"""
        if not self.is_token_valid():
            print("🔄 Токен истек или отсутствует, запрашиваю новый...")
            return self.get_access_token()
        return True
    
    def chat_completion(self, message, model="GigaChat", temperature=0.7, max_tokens=512):
        """
        Отправка сообщения в GigaChat
        
        Args:
            message: Текст сообщения
            model: Модель GigaChat (по умолчанию "GigaChat")
            temperature: Креативность ответа (0.0-1.0)
            max_tokens: Максимальная длина ответа
            
        Returns:
            Ответ от GigaChat или сообщение об ошибке
        """
        # Гарантируем действительность токена
        if not self.ensure_valid_token():
            return "Ошибка: не удалось получить действительный токен"
        
        try:
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.access_token}'
            }
            
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": message}],
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False
            }
            
            response = requests.post(
                self.chat_url, 
                headers=headers, 
                json=payload,
                verify=False,
                timeout=30
            )
            
            # Если токен истек (401), пробуем обновить и повторить запрос
            if response.status_code == 401:
                print("🔄 Токен истек, обновляю...")
                if self.get_access_token():
                    # Обновляем заголовок с новым токеном
                    headers['Authorization'] = f'Bearer {self.access_token}'
                    response = requests.post(
                        self.chat_url, 
                        headers=headers, 
                        json=payload,
                        verify=False,
                        timeout=30
                    )
            
            if response.status_code == 200:
                data = response.json()
                if 'choices' in data and len(data['choices']) > 0:
                    return data['choices'][0]['message']['content']
                else:
                    return "Ошибка: неожиданный формат ответа"
            else:
                return f"Ошибка API ({response.status_code}): {response.text}"
                
        except requests.exceptions.Timeout:
            return "Ошибка: превышено время ожидания ответа"
        except Exception as e:
            return f"Ошибка: {str(e)}"
    
    def chat_with_context(self, messages, model="GigaChat", temperature=0.7, max_tokens=512):
        """
        Отправка диалога с историей сообщений
        
        Args:
            messages: Список сообщений в формате [{"role": "user/assistant", "content": "текст"}, ...]
            model: Модель GigaChat
            temperature: Креативность ответа
            max_tokens: Максимальная длина ответа
            
        Returns:
            Ответ от GigaChat
        """
        if not self.ensure_valid_token():
            return "Ошибка: не удалось получить действительный токен"
        
        try:
            headers = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Authorization': f'Bearer {self.access_token}'
            }
            
            payload = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False
            }
            
            response = requests.post(
                self.chat_url, 
                headers=headers, 
                json=payload,
                verify=False,
                timeout=30
            )
            
            if response.status_code == 401 and self.get_access_token():
                headers['Authorization'] = f'Bearer {self.access_token}'
                response = requests.post(
                    self.chat_url, 
                    headers=headers, 
                    json=payload,
                    verify=False,
                    timeout=30
                )
            
            if response.status_code == 200:
                data = response.json()
                if 'choices' in data and len(data['choices']) > 0:
                    return data['choices'][0]['message']['content']
                else:
                    return "Ошибка: неожиданный формат ответа"
            else:
                return f"Ошибка API ({response.status_code}): {response.text}"
                
        except Exception as e:
            return f"Ошибка: {str(e)}"

# Пример использования
def main():
    # Ваши учетные данные
    CLIENT_ID = "019c36f7-a616-7237-add3-0f720204182c"
    CLIENT_SECRET = "6041f9f5-beeb-40cc-b399-933b42817892"
    RQUID = "363749e3-b166-4f16-98d0-667c9c5972fe"
    
    # Создаем клиент
    print("🚀 Инициализация GigaChat клиента...")
    client = GigaChatClient(CLIENT_ID, CLIENT_SECRET, RQUID)
    
    # Получаем первый токен
    if client.get_access_token():
        # Пример 1: Простой запрос
        print("\n💬 Пример 1: Простой запрос")
        response = client.chat_completion("Привет! Расскажи о себе в одном предложении.")
        print(f"🤖 GigaChat: {response}")
        
        
        # Проверка состояния токена
        print("\n🔍 Состояние токена:")
        if client.is_token_valid():
            expiry_time = datetime.fromtimestamp(client.token_expiry / 1000)
            time_left = (client.token_expiry - int(time.time() * 1000)) / 1000 / 60  # в минутах
            print(f"   ✅ Токен действителен")
            print(f"   ⏰ Истекает: {expiry_time}")
            print(f"   ⏳ Осталось: {time_left:.1f} минут")
        else:
            print("   ❌ Токен недействителен или истек")
    else:
        print("Не удалось инициализировать клиент. Проверьте учетные данные.")

if __name__ == "__main__":
    main()